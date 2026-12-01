from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from random import uniform
import time

from .paths import read_json, write_json


class DownloadError(ValueError):
    pass


def retry_after(value, now):
    if not value:
        return 0
    if value.isascii() and value.isdecimal():
        return int(value)
    try:
        date = parsedate_to_datetime(value)
        return max(0, date.timestamp() - now) if date.tzinfo else 0
    except (ValueError, TypeError, OverflowError):
        return 0


class RateLimiter:
    def __init__(self, config, state_path, clock=time.monotonic, wall=time.time, sleep=time.sleep, random=uniform):
        self.config, self.path = config, state_path
        self.clock, self.wall, self.sleep, self.random = clock, wall, sleep, random
        self.deadline = clock() + config["maxRunMinutes"] * 60
        self.count = 0
        self.last = clock()
        self.state = read_json(state_path) if state_path.exists() else {"nextRequest": 0, "scale": 1}
        self.not_before = clock() + max(0, self.state["nextRequest"] - wall())
        self.policy_delay = 0

    def wait(self):
        if self.count >= self.config["maxRequestsPerRun"]:
            raise DownloadError("Download request budget reached")
        delay = max(0, self.not_before - self.clock(), (self.last + self.policy_delay - self.clock()) if self.count else 0)
        if self.clock() + delay >= self.deadline:
            retry = datetime.fromtimestamp(self.wall() + delay, timezone.utc).isoformat()
            raise DownloadError(f"Run time budget reached. Earliest retry: {retry}")
        if delay:
            self.sleep(delay)
        self.count += 1
        self.last = self.clock()
        delay = self.random(self.config["minDelaySeconds"], self.config["maxDelaySeconds"]) * self.state["scale"]
        self.defer(max(delay, self.policy_delay))
        return min(self.config["requestTimeoutSeconds"], self.deadline - self.clock())

    def defer(self, seconds, limited=False):
        if limited:
            self.state["scale"] = min(self.config["maxDelayScale"],
                                      self.state["scale"] * self.config["adaptiveDelayMultiplier"])
        self.not_before = max(self.not_before, self.clock() + seconds)
        self.state["nextRequest"] = self.wall() + max(0, self.not_before - self.clock())
        write_json(self.path, self.state)

    def backoff(self, retry, response=None):
        status = response.status_code if response is not None else None
        server = retry_after(response.headers.get("Retry-After"), self.wall()) if response is not None else 0
        backoff = min(self.config["maxBackoffSeconds"], self.config["initialBackoffSeconds"] * 2 ** retry)
        self.defer(max(server, backoff), limited=status == 429)
