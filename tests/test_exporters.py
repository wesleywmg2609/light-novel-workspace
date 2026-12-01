from io import BytesIO
from zipfile import ZipFile
from scripts.exporters import export
from scripts.parsers.epub_parser import parse


def test_canonical_and_combined_txt_epub_round_trip(indexed):
    root, cfg = indexed
    [txt] = export(root, cfg, "txt", "1")
    assert "放課後の約束" in (root / txt).read_text(encoding="utf-8")
    [epub] = export(root, cfg, "epub", "1")
    data = (root / epub).read_bytes()
    with ZipFile(BytesIO(data)) as archive:
        assert archive.namelist()[0] == "mimetype"
        assert archive.testzip() is None
    result = parse(data, "fallback")
    assert [c.title for c in result.chapters] == ["Chapter 1", "Chapter 2"]
    assert "「また会おう」" in result.chapters[0].paragraphs
