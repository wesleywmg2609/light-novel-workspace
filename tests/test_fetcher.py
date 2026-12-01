from collections import deque
from datetime import datetime, timezone
from email.utils import format_datetime

import pytest
from scripts.utils import fetcher, rate_limiter

ROBOTS = b"User-agent: *\nDisallow: /private\n"


class Clock:
    now = 0.0

    def clock(self):
        return self.now

    def wall(self):
        return 1_800_000_000 + self.now

    def sleep(self, seconds):
        self.now += seconds


class Response:
    def __init__(self, status, data=b"", **headers):
        self.status_code, self.data, self.headers = status, data, headers

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def iter_content(self, _):
        yield self.data


class Session:
    def __init__(self, clock, *responses):
        self.clock = clock
        self.responses = deque(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((self.clock.now, url, kwargs))
        return self.responses.popleft()

    def close(self):
        pass


def setup(tmp_path, cfg, *responses):
    clock = Clock()
    settings = cfg["download"]
    limiter = rate_limiter.RateLimiter(settings, tmp_path / "rate.json", clock.clock, clock.wall,
                                       clock.sleep, lambda low, high: low)
    session = Session(clock, *responses)
    return fetcher.Fetcher(limiter, {"example.test"}, session), session


@pytest.mark.parametrize("http_date", [False, True])
def test_429_retry_after_spacing(workspace, tmp_path, http_date):
    _, cfg = workspace
    delta = 90
    header = str(delta) if not http_date else format_datetime(
        datetime.fromtimestamp(1_800_000_002 + delta, timezone.utc), usegmt=True)
    network, session = setup(tmp_path, cfg, Response(200, ROBOTS),
                             Response(429, **{"Retry-After": header}), Response(200, b"chapter"), Response(200, b"next"))
    assert network.get("https://example.test/one") == b"chapter"
    assert network.get("https://example.test/two") == b"next"
    assert [t for t, _, _ in session.calls] == [0, 2, 92, 95]
    assert all(not kw["allow_redirects"] for _, _, kw in session.calls)


def test_403_and_robots_disallow(workspace, tmp_path):
    _, cfg = workspace
    network, session = setup(tmp_path, cfg, Response(200, ROBOTS), Response(403))
    with pytest.raises(ValueError, match="disallows"):
        network.get("https://example.test/private/page")
    with pytest.raises(ValueError, match="403"):
        network.get("https://example.test/book")
    assert len(session.calls) == 2


def test_redirects_and_budgets(workspace, tmp_path):
    _, cfg = workspace
    cfg["download"]["maxRequestsPerRun"] = 2
    network, session = setup(tmp_path, cfg, Response(200, ROBOTS), Response(302, Location="/two"))
    with pytest.raises(ValueError, match="request budget"):
        network.get("https://example.test/one")
    assert len(session.calls) == 2


def test_robots_longest_path_and_end_anchor():
    policy = fetcher.RobotsPolicy("""User-agent: *
Disallow: /novel/*
Allow: /novel/index.htm$
Crawl-delay: 3.5
""")
    assert policy.permits("/novel/index.htm")
    assert not policy.permits("/novel/index.htm/extra")
    assert policy.delay == 3.5


def test_long_retry_persists(workspace, tmp_path):
    _, cfg = workspace
    network, session = setup(tmp_path, cfg, Response(200, ROBOTS), Response(429, **{"Retry-After": "4000"}))
    with pytest.raises(ValueError, match="Earliest retry"):
        network.get("https://example.test/one")
    from scripts.utils.paths import read_json
    assert read_json(tmp_path / "rate.json")["nextRequest"] == 1_800_004_002
