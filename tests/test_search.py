from scripts import progress
from scripts.retrieval.search import Retrieval


def test_trigram_short_query_and_context(indexed):
    root, cfg = indexed
    progress.update(root, {"completedVolumes": ["1", "1.5"]})
    r = Retrieval(root, cfg)
    assert len(r.search("沙季")) == 2
    assert len(r.search("約束")) == 1
    [hit] = r.search("放課後の約束", volume="1")
    assert hit["text"] == "沙季守著放課後の約束。"
    assert hit["context"][1]["text"] == "「また会おう」"
    [excerpt] = r.read_chapter(hit["chapterId"], 1, 1)
    assert excerpt["citation"] == hit["citation"]
    lines = (root / hit["sourcePath"]).read_text(encoding="utf-8").splitlines()
    assert excerpt["sourceLine"] == hit["sourceLine"] == 4
    assert lines[excerpt["sourceLine"] - 1] == excerpt["text"]
    following = hit["context"][1]
    assert following["sourceLine"] == 6
    assert lines[following["sourceLine"] - 1] == following["text"]
    assert r.search("沙季", from_volume="1.5")[0]["volumeId"] == "1.5"
    assert r.search('\" OR 1=1 --') == []


def test_alias_expansion_requires_current_evidence(indexed):
    from scripts.utils.paths import write_json
    root, cfg = indexed
    progress.update(root, {"completedVolumes": ["1"]})
    r = Retrieval(root, cfg)
    rows = r.search("沙季")
    write_json(root / "knowledge/aliases.json", [{"names": ["沙季", "ミナ"], "evidence": rows}])
    assert r.search("ミナ")[0]["text"].startswith("沙季")
    progress.update(root, {"completedVolumes": []})
    assert Retrieval(root, cfg).search("ミナ") == []
