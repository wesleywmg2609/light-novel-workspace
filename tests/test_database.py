import sqlite3
from scripts import processor, validator
from scripts.database import indexer, migrations
from scripts.database.connection import connect


def test_incremental_processing_and_rebuild(indexed):
    root, cfg = indexed
    old = list(processor.chapters(processor.metadata(root)))
    assert processor.process(root, cfg["processing"])["chapters"] == 3
    assert indexer.update(root)["changedChapters"] == 0
    source = root / old[0][1]["sourcePath"]
    source.write_bytes(source.read_bytes().replace("放課後".encode(), "夕方".encode()))
    processor.process(root, cfg["processing"])
    changed = list(processor.chapters(processor.metadata(root)))
    assert [c["id"] for _, c in changed] == [c["id"] for _, c in old]
    assert changed[0][1]["contentHash"] != old[0][1]["contentHash"]
    assert changed[1][1]["contentHash"] == old[1][1]["contentHash"]
    assert indexer.update(root)["changedChapters"] == 1
    (root / "index/search.db").write_bytes(b"corrupt cache")
    assert indexer.update(root, rebuild=True)["chapters"] == 3
    assert validator.validate(root, cfg) == []


def test_schema_and_fallback(monkeypatch, indexed):
    root, cfg = indexed
    monkeypatch.setattr(migrations, "trigram", lambda _: False)
    assert not indexer.update(root, rebuild=True)["fts5Trigram"]
    with connect(root, read=True) as conn:
        assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert conn.execute("PRAGMA user_version").fetchone()[0] == 1
    from scripts.retrieval.search import Retrieval
    assert len(Retrieval(root, cfg, True).search("放課後の約束")) == 1


def test_duplicate_content_reported(indexed):
    root, cfg = indexed
    path = root / "original/txt/1.5/duplicate.txt"
    path.write_text("後記\n沙季が南の町へ行く。\n", encoding="utf-8")
    processor.process(root, cfg["processing"])
    indexer.update(root)
    assert "Duplicate chapter content detected" in validator.validate(root, cfg)
