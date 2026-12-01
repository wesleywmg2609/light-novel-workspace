from datetime import datetime, timezone
from html import escape
from io import BytesIO
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile
from xml.etree import ElementTree as ET

from ..config import ROOT
from ..parsers import epub_parser
from ..processor import chapter_text
from ..utils.hashing import digest
from ..utils.paths import inside

XML = '<?xml version="1.0" encoding="UTF-8"?>'
XHTML = 'xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops"'
CONTAINER = XML + """<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
<rootfiles><rootfile full-path="EPUB/package.opf" media-type="application/oebps-package+xml"/></rootfiles>
</container>"""


def image_type(data):
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png", "image/png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg", "image/jpeg"
    if data.startswith((b"GIF87a", b"GIF89a")):
        return "gif", "image/gif"
    raise ValueError("Unsupported illustration format")


def read_image(root, chapter, image):
    if "cachedPath" in image:
        target = inside(root, image["cachedPath"])
        if not target.is_relative_to(inside(root, "cache/images")):
            raise ValueError("Cached illustration path leaves cache/images")
    elif "archiveMember" in image:
        with ZipFile(inside(root, chapter["sourcePath"])) as archive:
            member = archive.getinfo(image["archiveMember"])
            if member.file_size > epub_parser.MAX_MEMBER:
                raise ValueError("Illustration exceeds size limit")
            return archive.read(member)
    else:
        source = inside(root, chapter["sourcePath"])
        url = urlsplit(image["source"])
        if url.scheme or url.netloc:
            raise ValueError("Remote illustrations must be cached")
        target = inside(source.parent, unquote(url.path))
    if target.stat().st_size > epub_parser.MAX_MEMBER:
        raise ValueError("Illustration exceeds size limit")
    return target.read_bytes()


def page(title, body, lang):
    title = escape(title)
    return (XML + f'<html {XHTML} xml:lang="{escape(lang)}"><head><title>{title}</title>'
            '<link rel="stylesheet" href="style.css"/></head>'
            f'<body><h1>{title}</h1>{body}</body></html>')


def render(root, book, volume, chapters, illustrations=False):
    title = f'{book["title"]} — {volume["title"]}'
    lang = book["contentLanguage"] or "und"
    files = {}
    manifest = []
    spine = []
    links = []
    images = {}

    def add(id_, href, kind, data, properties=""):
        extra = f' properties="{properties}"' if properties else ""
        manifest.append(f'<item id="{id_}" href="{href}" media-type="{kind}"{extra}/>')
        files[href] = data

    def attach(data, cover=False):
        image_hash = digest(data)
        if image_hash not in images:
            suffix, kind = image_type(data)
            img_id = f"image-{len(images) + 1}"
            images[image_hash] = f"{img_id}.{suffix}"
            add(img_id, images[image_hash], kind, data, "cover-image" if cover else "")
        return images[image_hash]

    add("style", "style.css", "text/css", (ROOT / "templates/epub/style.css").read_bytes())
    if illustrations and book.get("coverPath"):
        cover = inside(root, "original", book["coverPath"])
        if not cover.is_relative_to(inside(root, "original")):
            raise ValueError("Cover path leaves original/")
        if cover.stat().st_size > epub_parser.MAX_MEMBER:
            raise ValueError("Cover exceeds size limit")
        cover_name = attach(cover.read_bytes(), cover=True)
        add("cover", "cover.xhtml", "application/xhtml+xml",
            page(title, f'<img src="{cover_name}" alt=""/>', lang))
        spine.append('<itemref idref="cover"/>')
    for i, chapter in enumerate(chapters, 1):
        label = chapter["title"]
        id_, filename = f"ch-{i}", f"ch-{i}.xhtml"
        paragraphs = chapter_text(root, chapter)
        artwork = {}
        if illustrations:
            for image in chapter.get("illustrations", []):
                try:
                    name = attach(read_image(root, chapter, image))
                except (OSError, ValueError, KeyError):
                    continue
                alt = escape(image.get("alt", ""))
                artwork.setdefault(image["afterParagraph"], []).append(f'<img src="{name}" alt="{alt}"/>')
        body = list(artwork.get(0, []))
        for j, text in enumerate(paragraphs, 1):
            body.append(f"<p>{escape(text)}</p>")
            body.extend(artwork.get(j, []))
        if not body:
            continue
        add(id_, filename, "application/xhtml+xml", page(label, "".join(body), lang))
        spine.append(f'<itemref idref="{id_}"/>')
        links.append(f'<li><a href="{filename}">{escape(label)}</a></li>')
    nav = '<nav epub:type="toc" id="toc"><ol>' + "".join(links) + "</ol></nav>"
    if not spine:
        raise ValueError("No exportable chapters. Enable illustrations for image-only content")
    add("nav", "nav.xhtml", "application/xhtml+xml", page(title, nav, lang), "nav")
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    creator = f'<dc:creator>{escape(book["author"])}</dc:creator>' if book["author"] else ""
    files["package.opf"] = XML + f"""<package xmlns="http://www.idpf.org/2007/opf" version="3.0" unique-identifier="id">
    <metadata xmlns:dc="http://purl.org/dc/elements/1.1/">
      <dc:identifier id="id">urn:light-novel-workspace:{book['id']}:{volume['id']}</dc:identifier>
      <dc:title>{escape(title)}</dc:title><dc:language>{escape(lang)}</dc:language>{creator}
      <meta property="dcterms:modified">{stamp}</meta>
    </metadata><manifest>{''.join(manifest)}</manifest><spine>{''.join(spine)}</spine></package>"""
    out = BytesIO()
    with ZipFile(out, "w", ZIP_DEFLATED) as archive:
        archive.writestr("mimetype", "application/epub+zip", ZIP_STORED)
        archive.writestr("META-INF/container.xml", CONTAINER)
        for name, item in files.items():
            archive.writestr(f"EPUB/{name}", item)
    data = out.getvalue()
    validate(data)
    return data


def validate(data):
    with ZipFile(BytesIO(data)) as archive:
        if not archive.infolist():
            raise ValueError("Empty EPUB archive")
        first = archive.infolist()[0]
        if first.filename != "mimetype" or first.compress_type != ZIP_STORED or first.extra:
            raise ValueError("EPUB mimetype must be first, uncompressed and contain no extra field")
        if archive.read("mimetype") != b"application/epub+zip":
            raise ValueError("Invalid EPUB media type")
        location = ET.fromstring(archive.read("META-INF/container.xml")).find(".//{*}rootfile")
        package_path = epub_parser.member("", location.attrib["full-path"])
        package = ET.fromstring(archive.read(package_path))
        if package.attrib.get("version") != "3.0":
            raise ValueError("Expected an EPUB3 package")
        items = {item.attrib["id"]: item.attrib for item in package.findall("{*}manifest/{*}item")}
        if sum("nav" in item.get("properties", "").split() for item in items.values()) != 1:
            raise ValueError("EPUB3 must contain one navigation document")
        spine = package.findall("{*}spine/{*}itemref")
        if not spine or any(items.get(item.attrib.get("idref"), {}).get("media-type")
                            != "application/xhtml+xml" for item in spine):
            raise ValueError("Invalid EPUB reading spine")
        for item in items.values():
            data_path = epub_parser.member(package_path, item["href"])
            if item["media-type"] == "application/xhtml+xml":
                document = ET.fromstring(archive.read(data_path))
                for element in document.iter():
                    link = element.attrib.get("href") or element.attrib.get("src")
                    if link:
                        archive.getinfo(epub_parser.member(data_path, link))
            else:
                archive.getinfo(data_path)
        if archive.testzip():
            raise ValueError("EPUB archive member failed CRC validation")
