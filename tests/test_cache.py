import pytest
from scripts.providers import wenku8
from scripts.processor import process


def test_download_resume_preserves_completed_and_reuses_cache(workspace, monkeypatch):
    root, cfg = workspace
    cfg["download"]["enabled"] = True
    detail = '<title>纸星 - 示例</title><div id="content">小说作者：山田</div>'.encode("gbk")
    toc = ('<table><tr><td class="vcss">第一卷</td><td class="ccss"><a href="101.htm">序幕</a></td>'
           '<td class="ccss"><a href="102.htm">終幕</a></td></tr></table>').encode("gbk", errors="replace")
    calls = []

    def get(_, url):
        calls.append(url)
        if url.endswith("/book/12.htm"):
            return detail
        if url.endswith("/index.htm"):
            return toc
        if url.endswith("102.htm") and calls.count(url) == 1:
            raise ValueError("Interrupted")
        return ('<div id="title">手紙</div><div id="content">これは手紙。<br>星が出た。</div>').encode()
    monkeypatch.setattr(wenku8.Fetcher, "get", get)
    options = dict(network=True, policy=True)
    with pytest.raises(ValueError, match="Interrupted"):
        wenku8.run(root, cfg, "12", ["1"], **options)
    assert len(wenku8.status(root)["completed"]) == 1
    assert process(root, cfg["processing"])["chapters"] == 1
    result = wenku8.run(root, cfg, resume=True, **options)
    assert len(result["completed"]) == 2
    assert len(calls) == 5
    assert process(root, cfg["processing"])["chapters"] == 2


def test_explicit_permissions_checked_before_fetch(workspace, monkeypatch):
    root, cfg = workspace
    cfg["download"]["enabled"] = True
    monkeypatch.setattr(wenku8, "Fetcher", lambda *args: pytest.fail("Fetched without permission"))
    with pytest.raises(PermissionError):
        wenku8.run(root, cfg, "12", ["1"], network=True)
