import re
from bs4 import BeautifulSoup, Comment, NavigableString, Tag
from ..models import ParsedBook, ParsedChapter
from ..utils.encoding import decode

BLOCKS = {"p", "div", "section", "article", "li", "blockquote", "pre", "h1", "h2", "h3", "h4", "h5", "h6"}
BLOCKED = re.compile(r"^(?:just a moment|access denied|forbidden|attention required|sign in|log in)(?:[ .!…|:-]|$)", re.I)


def parse(data, fallback, strict=False, split_points=None):
    split_points = split_points or {}
    soup = BeautifulSoup(decode(data), "html.parser")
    page_title = soup.title.get_text(strip=True) if soup.title else ""
    if soup.select_one("#challenge-form, #cf-challenge-running, input[type=password]") or BLOCKED.search(page_title):
        raise ValueError("Source contains a login or access challenge")
    if "因版权问题" in soup.get_text() or "因版權問題" in soup.get_text():
        raise ValueError("Source contains a copyright removal notice")
    title_node = soup.select_one("#title, h1, h2")
    title = title_node.get_text(strip=True) if title_node else page_title or fallback
    root = soup.select_one("#content, main, article")
    if root is None:
        if strict:
            raise ValueError("Chapter content element is missing")
        root = soup.body or soup
    for tag in root.select("script, style, head, nav, #contentdp, .advertisement, .advert, .adsbygoogle"):
        tag.decompose()
    if title_node and title_node in root.descendants and not split_points:
        title_node.decompose()
    chunks, body, images = [], [], []
    chapters, seen = [], set()
    key = "1"

    def flush():
        text = "".join(chunks).strip("\r\n\t")
        if text.strip():
            body.append(text)
        chunks.clear()

    def visit(node):
        nonlocal key, title
        if isinstance(node, Comment):
            return
        if isinstance(node, NavigableString):
            text = str(node)
            if text.strip() or chunks and "\n" not in text:
                chunks.append(re.sub(r"[\r\n\t]+", " ", text))
            return
        if not isinstance(node, Tag):
            return
        anchor = node.get("id") or (node.get("name") if node.name == "a" else None)
        if anchor in split_points and anchor not in seen:
            flush()
            if body or images:
                chapters.append(ParsedChapter(key, title, body.copy(), images.copy()))
                body.clear()
                images.clear()
            seen.add(anchor)
            key = "#" + anchor
            title = split_points[anchor]
            if node.name in {"h1", "h2", "h3", "h4", "h5", "h6"} and node.get_text(strip=True) == title:
                return
        if node.name in BLOCKS or node.name in {"br", "img"}:
            flush()
        if node.name == "img" and node.get("src"):
            images.append({"afterParagraph": len(body), "source": node["src"], "alt": node.get("alt", "")})
        for child in node.children:
            visit(child)
        if node.name in BLOCKS:
            flush()

    visit(root)
    flush()
    if body or images:
        chapters.append(ParsedChapter(key, title, body, images))
    if not chapters:
        raise ValueError("No chapter content found")
    meta = soup.find("meta", attrs={"name": re.compile(r"^author$", re.I)})
    language = soup.html.get("lang", "") if soup.html else ""
    return ParsedBook(chapters, page_title,
                      meta.get("content", "") if meta else "", language)
