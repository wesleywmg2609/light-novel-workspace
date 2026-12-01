from io import BytesIO
from zipfile import ZipFile

import pytest
from scripts.parsers import epub_parser, html_parser, txt_parser


def test_html_encoding_and_paragraphs():
    source = '<meta charset="gbk"><div id="title">序章</div><div id="content">初次见面。<br><br>「你好！」<span>文库</span><div id="contentdp">广告</div></div>'
    chapter = html_parser.parse(source.encode("gbk"), "fallback", strict=True).chapters[0]
    assert chapter.title == "序章"
    assert chapter.paragraphs == ["初次见面。", "「你好！」文库"]
    result = html_parser.parse("<article><p>「約束」</p><img src='one.jpg'><p>月が出た。</p></article>".encode(), "題")
    assert result.chapters[0].paragraphs == ["「約束」", "月が出た。"]
    assert result.chapters[0].illustrations[0]["afterParagraph"] == 1


@pytest.mark.parametrize("page", [b'<title>Access Denied</title><main>fake</main>',
                                  b'<main><input type="password">Login</main>'])
def test_error_pages_rejected(page):
    with pytest.raises(ValueError):
        html_parser.parse(page, "chapter")


def test_txt_ambiguous_mapping(workspace):
    _, cfg = workspace
    pattern = cfg["processing"]["chapterHeadingPattern"]
    content = "  雨が降る。\r\n\r\n「雨だ」".encode()
    with pytest.raises(ValueError, match="Ambiguous"):
        txt_parser.parse(content, "Side story", pattern)
    full = txt_parser.parse(content, "Side story", pattern, single=True)
    assert full.chapters[0].paragraphs == ["  雨が降る。", "「雨だ」"]


def epub_fixture(extra=None):
    buffer = BytesIO()
    with ZipFile(buffer, "w") as archive:
        archive.writestr("mimetype", "application/epub+zip")
        archive.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="OEBPS/book.opf"/></rootfiles></container>')
        archive.writestr("OEBPS/book.opf", """<package version="2.0"><metadata>
        <title>星</title><creator>原作者</creator><language>ja</language></metadata>
        <manifest><item id="first" href="z.xhtml" media-type="application/xhtml+xml"/>
        <item id="second" href="a.xhtml" media-type="application/xhtml+xml"/>
        <item id="toc" href="toc.ncx" media-type="application/x-dtbncx+xml"/></manifest>
        <spine toc="toc"><itemref idref="first"/><itemref idref="second"/></spine></package>""")
        archive.writestr("OEBPS/toc.ncx", '<ncx><navMap><navPoint><navLabel><text>前書き</text></navLabel><content src="z.xhtml"/></navPoint></navMap></ncx>')
        archive.writestr("OEBPS/z.xhtml", "<body><p>先。</p></body>")
        archive.writestr("OEBPS/a.xhtml", "<body><h1>終章</h1><p>後。</p></body>")
        if extra:
            archive.writestr(extra, "data")
    return buffer.getvalue()


def test_epub_spine_and_metadata():
    result = epub_parser.parse(epub_fixture(), "fallback")
    assert (result.title, result.author, result.language) == ("星", "原作者", "ja")
    assert [c.title for c in result.chapters] == ["前書き", "終章"]
    assert [c.paragraphs for c in result.chapters] == [["先。"], ["後。"]]


def test_epub_navigation_splits_shared_spine_item():
    result = html_parser.parse(
        '<main><h1 id="opening">序</h1><p>先。</p><h2 id="ending">終</h2><p>後。</p></main>'.encode(),
        "fallback", split_points={"opening": "序", "ending": "終"})
    assert [(c.key, c.title, c.paragraphs) for c in result.chapters] == [
        ("#opening", "序", ["先。"]), ("#ending", "終", ["後。"])]


@pytest.mark.parametrize("extra", ["../escape", "META-INF/encryption.xml"])
def test_epub_unsafe_archive(extra):
    with pytest.raises(ValueError):
        epub_parser.parse(epub_fixture(extra), "fallback")
