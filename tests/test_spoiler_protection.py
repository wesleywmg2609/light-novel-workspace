import pytest

from scripts import progress, processor
from scripts.knowledge import manager
from scripts.retrieval.search import Retrieval
from scripts.agent.agent import boundary
from scripts.agent.conversation import Conversation


def test_boundaries_and_explicit_override(indexed):
    root, cfg = indexed
    r = Retrieval(root, cfg)
    assert r.search("沙季") == []
    cid = next(iter(r.chapters))
    progress.update(root, {"currentVolume": "1", "currentChapterId": cid, "currentParagraph": 1})
    safe = Retrieval(root, cfg)
    [hit] = safe.search("沙季")
    assert len(hit["context"]) == 1
    assert safe.search("秘密") == []
    assert len(Retrieval(root, cfg, override=True).search("沙季")) == 2
    progress.update(root, {"currentVolume": "1.5"})
    assert Retrieval(root, cfg).search("沙季") == []


def test_volume_progress_can_precede_import(indexed):
    root, cfg = indexed
    saved = progress.update(root, {"completedVolumes": ["1", "2"], "currentVolume": "9"})
    assert saved["completedVolumes"] == ["1", "2"]
    assert saved["currentVolume"] == "9"
    assert saved["currentChapterId"] is None
    assert {hit["volumeId"] for hit in Retrieval(root, cfg).search("沙季")} == {"1"}
    with pytest.raises(ValueError, match="Import the current volume"):
        progress.update(root, {"currentChapterId": "unknown"})
    assert progress.read(root) == saved


def test_knowledge_and_history_blocked_after_rollback(indexed):
    root, cfg = indexed
    progress.update(root, {"completedVolumes": ["1.5"]})
    permitted = Retrieval(root, cfg)
    rows = permitted.search("沙季")
    manager.save(root, "volume-summary", "bonus", f"旅 {rows[0]['citation']}", rows, permitted)
    conversation = Conversation(root, cfg["agent"], "reading")
    old = boundary(permitted)
    conversation.record(old, "question", "answer")
    assert conversation.recall(old)[1].text == "answer"
    progress.update(root, {"completedVolumes": ["1"]})
    rolled_back = Retrieval(root, cfg)
    assert conversation.recall(boundary(rolled_back)) == []
    assert manager.load(root, "volume-summary", "bonus", rolled_back) is None


def test_changed_source_requires_reconfirmation(indexed):
    root, cfg = indexed
    progress.update(root, {"completedVolumes": ["1"]})
    r = Retrieval(root, cfg)
    first = next(iter(r.chapters))
    assert r.allowed[first] == 2
    path = root / r.chapters[first][1]["sourcePath"]
    path.write_bytes(path.read_bytes().replace("沙季守".encode(), "先月、沙季守".encode()))
    processor.process(root, cfg["processing"])
    assert first not in Retrieval(root, cfg).allowed
