import socket
import pytest
from scripts import importer
from scripts.config import load


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def denied(*args, **kwargs):
        pytest.fail("Tests must never open network connections")
    monkeypatch.setattr(socket.socket, "connect", denied)
    monkeypatch.setattr(socket.socket, "connect_ex", denied)


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    library = tmp_path / "novels"
    library.mkdir()
    monkeypatch.setattr(importer, "library", lambda: library)
    importer.add("sample", "紙の星")
    return importer.novel_root("sample"), load()


@pytest.fixture
def indexed(workspace, tmp_path):
    from scripts import processor
    from scripts.database.indexer import update
    root, cfg = workspace
    files = [
        ("1", "first.txt", "Chapter 1\n沙季守著放課後の約束。\n「また会おう」\n\nChapter 2\nまだ読んでいない秘密。\n"),
        ("1.5", "bonus.txt", "プロローグ\n沙季が南の町へ行く。\n"),
    ]
    for order, (volume, name, content) in enumerate(files, 1):
        source = tmp_path / name
        source.write_text(content, encoding="utf-8")
        importer.import_source(root, source, volume, order=order)
    assert processor.process(root, cfg["processing"])["failures"] == {}
    update(root)
    return root, cfg
