from io import BytesIO
from pathlib import PurePosixPath
import posixpath
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile, BadZipFile
from bs4 import BeautifulSoup

from . import html_parser
from ..models import ParsedBook

MAX_MEMBER = 24 * 1024 * 1024
MAX_TOTAL = 220 * 1024 * 1024


def member(base, href):
    url = urlsplit(href)
    if url.scheme or url.netloc or url.query:
        raise ValueError("External EPUB manifest reference")
    path = unquote(url.path)
    full = posixpath.normpath(posixpath.join(posixpath.dirname(base), path)) if path else base
    if full.startswith(("/", "../")) or full == ".." or "\\" in full or ":" in full:
        raise ValueError("Unsafe EPUB archive path")
    return full


def parse(data, fallback):
    try:
        with ZipFile(BytesIO(data)) as archive:
            return read_book(archive, fallback)
    except (BadZipFile, ET.ParseError, KeyError, RuntimeError, AttributeError) as exc:
        raise ValueError("Invalid or unsupported EPUB structure") from exc


def target(base, href, title):
    return {"path": member(base, href), "fragment": unquote(urlsplit(href).fragment), "title": title}


def read_book(archive, fallback):
    entries = archive.infolist()
    names = {entry.filename for entry in entries}
    if (len(entries) > 10000 or len(names) != len(entries)
            or sum(entry.file_size for entry in entries) > MAX_TOTAL
            or any(entry.file_size > MAX_MEMBER for entry in entries)):
        raise ValueError("EPUB exceeds archive safety limits")
    if any(entry.flag_bits & 1 for entry in entries) or "META-INF/encryption.xml" in names:
        raise ValueError("Encrypted or obfuscated EPUB content is unsupported")
    for name in names:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or "\\" in name or ":" in name:
            raise ValueError("Unsafe EPUB archive path")
    if archive.read("mimetype") != b"application/epub+zip":
        raise ValueError("Invalid EPUB media type")
    package_path = ET.fromstring(archive.read("META-INF/container.xml")).find(".//{*}rootfile").attrib["full-path"]
    package = ET.fromstring(archive.read(member("", package_path)))
    metadata = package.find("{*}metadata")
    manifest = {item.attrib["id"]: item.attrib for item in package.findall("{*}manifest/{*}item")}
    nav = []
    for item in manifest.values():
        if "nav" in item.get("properties", "").split():
            path = member(package_path, item["href"])
            soup = BeautifulSoup(archive.read(path), "html.parser")
            toc = soup.find("nav", attrs={"epub:type": "toc"}) or soup.nav
            if toc:
                nav.extend(target(path, a["href"], a.get_text(strip=True))
                           for a in toc.find_all("a", href=True))
        elif item.get("media-type") == "application/x-dtbncx+xml":
            path = member(package_path, item["href"])
            ncx = ET.fromstring(archive.read(path))
            nav.extend(target(path, point.find("{*}content").attrib["src"],
                              point.findtext("{*}navLabel/{*}text", ""))
                       for point in ncx.findall(".//{*}navPoint"))
    labels = {}
    anchors = {}
    for item in nav:
        if not item["title"]:
            continue
        if item["fragment"]:
            anchors.setdefault(item["path"], {}).setdefault(item["fragment"], item["title"])
        else:
            labels.setdefault(item["path"], item["title"])
    chapters = []
    visited = set()
    for reference in package.findall("{*}spine/{*}itemref"):
        item = manifest[reference.attrib["idref"]]
        path = member(package_path, item["href"])
        if reference.get("linear") == "no" or "nav" in item.get("properties", "").split():
            continue
        if path in visited:
            continue
        visited.add(path)
        if item.get("media-type") not in {"application/xhtml+xml", "text/html"}:
            raise ValueError("Unsupported EPUB spine media type")
        content = html_parser.parse(archive.read(path), labels.get(path) or PurePosixPath(path).stem,
                                    split_points=anchors.get(path))
        for chapter in content.chapters:
            chapter.key = path + (chapter.key if chapter.key.startswith("#") else "")
            for image in chapter.illustrations:
                url = urlsplit(image["source"])
                if not url.scheme and not url.netloc:
                    image["archiveMember"] = member(path, image["source"])
            chapters.append(chapter)
    if not chapters:
        raise ValueError("EPUB spine has no readable chapters")
    return ParsedBook(chapters, metadata.findtext("{*}title", fallback),
                      metadata.findtext("{*}creator", ""), metadata.findtext("{*}language", ""), nav)
