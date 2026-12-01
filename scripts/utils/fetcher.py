import re
from urllib.parse import unquote, urljoin, urlsplit

import requests

from .rate_limiter import DownloadError

USER_AGENT = "LightNovelWorkspace/1.0"
MAX_BYTES = 12 * 1024 * 1024


class RobotsPolicy:
    def __init__(self, text):
        groups = []
        agents, entries = [], []
        for raw in text.splitlines():
            key, _, value = raw.partition("#")[0].partition(":")
            key, value = key.strip().lower(), value.strip()
            if key == "user-agent" and value:
                if entries:
                    groups.append((agents, entries))
                    agents, entries = [], []
                agents.append(value.lower())
            elif agents and key in {"allow", "disallow", "crawl-delay", "request-rate"}:
                entries.append((key, value))
        if agents:
            groups.append((agents, entries))
        if not groups:
            raise DownloadError("Source did not return a readable robots policy")
        token = USER_AGENT.split("/")[0].lower()
        candidates = [(max((len(a) if a != "*" else 0 for a in names
                           if a == "*" or a == token), default=-1), rules)
                      for names, rules in groups]
        best = max(match for match, _ in candidates)
        self.rules, self.delay = [], 0
        for match, rules in candidates:
            if match < 0 or match != best:
                continue
            for key, value in rules:
                if key in {"allow", "disallow"} and value:
                    rule = unquote(value)
                    terminal = rule.endswith("$")
                    pattern = re.escape(rule[:-1] if terminal else rule).replace(r"\*", ".*")
                    self.rules.append((len(rule.replace("*", "").removesuffix("$")), key == "allow",
                                       re.compile(pattern + ("$" if terminal else ""))))
                elif key == "crawl-delay" and re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]+)?", value):
                    self.delay = max(self.delay, float(value))
                elif key == "request-rate" and re.fullmatch(r"[1-9][0-9]{0,7}/[0-9]{1,8}", value):
                    count, period = map(int, value.split("/"))
                    self.delay = max(self.delay, period / count)

    def permits(self, path):
        candidates = [(size, allow) for size, allow, pattern in self.rules if pattern.match(unquote(path))]
        return max(candidates, default=(0, True))[1]


class Fetcher:
    def __init__(self, limiter, hosts, session=None):
        self.limiter, self.hosts = limiter, hosts
        self.session = session or requests.Session()
        self.session.trust_env = False
        self.policy = {}

    def close(self):
        self.session.close()

    def check_url(self, url):
        p = urlsplit(url)
        path = unquote(p.path)
        if (p.scheme != "https" or p.netloc not in self.hosts or p.query or p.fragment
                or any(part in {".", ".."} for part in path.split("/"))
                or "\\" in path or any(ord(ch) < 32 for ch in url)):
            raise DownloadError("Unapproved source URL or redirect")
        return p

    def rules(self, url):
        host = self.check_url(url).netloc
        if host not in self.policy:
            robots = f"https://{host}/robots.txt"
            try:
                text = self.get(robots, policy_check=False).decode("utf-8-sig")
            except (ValueError, UnicodeError):
                raise DownloadError("Unable to verify robots.txt. Download stopped") from None
            rules = RobotsPolicy(text)
            self.policy[host] = rules
            self.limiter.policy_delay = max(rules.delay, self.limiter.policy_delay)
            self.limiter.defer(self.limiter.policy_delay)
        if not self.policy[host].permits(urlsplit(url).path or "/"):
            raise DownloadError("Source robots policy disallows this URL")

    def get(self, url, policy_check=True):
        max_retries = self.limiter.config["maxRetries"]
        retry = redirects = 0
        while True:
            self.check_url(url)
            if policy_check:
                self.rules(url)
            timeout = self.limiter.wait()
            try:
                with self.session.get(url, headers={"User-Agent": USER_AGENT},
                                      timeout=timeout, allow_redirects=False, stream=True) as response:
                    status = response.status_code
                    if status in {301, 302, 303, 307, 308}:
                        target = urljoin(url, response.headers.get("Location", ""))
                        if not policy_check or redirects >= 4:
                            raise DownloadError("Source redirected a policy check or exceeded the redirect limit")
                        parsed = self.check_url(target)
                        if "login" in parsed.path.lower() or "challenge" in parsed.path.lower():
                            raise DownloadError("Source redirected to login or an access challenge")
                        url, redirects = target, redirects + 1
                        continue
                    if status in {401, 403} or response.headers.get("CF-Mitigated") == "challenge":
                        raise DownloadError(f"Source denied access or presented a challenge (HTTP {status})")
                    if status == 429 or 500 <= status < 600:
                        self.limiter.backoff(retry, response)
                    elif status == 200:
                        data = bytearray()
                        for chunk in response.iter_content(65536):
                            if self.limiter.clock() >= self.limiter.deadline:
                                raise DownloadError("Download run time budget reached while receiving content")
                            data.extend(chunk)
                            if len(data) > MAX_BYTES:
                                raise DownloadError("Source response exceeds size limit")
                        return bytes(data)
                    else:
                        raise DownloadError(f"Source returned HTTP {status}")
            except (requests.Timeout, requests.ConnectionError, requests.exceptions.ChunkedEncodingError):
                self.limiter.backoff(retry)
                status = "connection failure"
            if retry >= max_retries:
                raise DownloadError(f"Source retry limit reached ({status})")
            retry += 1
