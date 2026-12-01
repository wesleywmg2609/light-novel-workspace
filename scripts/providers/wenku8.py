import re
from urllib.parse import urljoin, urlsplit

from bs4 import BeautifulSoup

from ..parsers.html_parser import parse, BLOCKED
from ..utils.encoding import decode
from ..utils.cache import Cache
from ..utils.fetcher import Fetcher
from ..utils.locking import lock
from ..utils.paths import inside, read_json, write_json
from ..utils.rate_limiter import DownloadError, RateLimiter

HOST = "www.wenku8.net"
SITE = f"https://{HOST}"
IMAGE_HOST = "img.wenku8.com"
URL = re.compile(r"https://www\.wenku8\.net/novel/([0-9]{1,6})/([0-9]{1,9})/index\.htm")


def source_id(source):
    if re.fullmatch(r"[0-9]{1,9}", source) and int(source):
        return int(source)
    match = URL.fullmatch(source)
    if match and int(match[2]) and int(match[1]) == int(match[2]) // 1000:
        return int(match[2])
    raise ValueError("Supply a positive Wenku8 ID or its HTTPS catalogue URL")


def checked_soup(data):
    soup = BeautifulSoup(decode(data), "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    if BLOCKED.search(title) or soup.select_one("#challenge-form, input[type=password]"):
        raise DownloadError("Source requested login or presented an access challenge")
    if re.search(r"因版权问题|因版權問題|版权原因|版權原因", soup.get_text()):
        raise DownloadError("Source reported copyright removal")
    return soup


def catalogue(data, base):
    soup = checked_soup(data)
    volumes = []
    for cell in soup.select("td.vcss, td.ccss"):
        if "vcss" in cell.get("class", []):
            volumes.append({"id": str(len(volumes) + 1), "title": cell.get_text(strip=True), "chapters": []})
        elif volumes and (anchor := cell.find("a", href=True)):
            url = urljoin(base, anchor["href"])
            if not re.fullmatch(re.escape(base.rsplit("/", 1)[0]) + r"/[0-9]+\.htm", url):
                raise DownloadError("Unexpected catalogue chapter URL")
            title = anchor.get_text(strip=True)
            volumes[-1]["chapters"].append({"title": title, "url": url})
    if not any(v["chapters"] for v in volumes):
        raise DownloadError("No chapters in the source catalogue")
    return volumes


def details(data):
    soup = checked_soup(data)
    main = soup.select_one("#content")
    if main is None or soup.title is None:
        raise DownloadError("Missing source metadata")
    text = main.get_text("\n", strip=True)
    author = re.search(r"(?:小说作者|小說作者)[：:]\s*([^\n]+)", text)
    return {"title": soup.title.get_text(strip=True).split(" - ")[0], "author": author[1] if author else ""}


def status(root):
    path = inside(root, "cache/download.json")
    return read_json(path) if path.exists() else {}


def run(root, config, source=None, selection=(), preview=False, network=False, policy=False,
        refresh=False, resume=False):
    from ..importer import library
    from ..processor import metadata
    cfg = config["download"]
    if not cfg["enabled"] or not network or not policy:
        raise PermissionError("Download requires enabled configuration, explicit network consent and confirmed site permission")
    if resume and not cfg["resumeEnabled"]:
        raise ValueError("Download resume is disabled")
    state_path = inside(root, "cache/download.json")
    with lock(inside(library(), ".wenku8.lock")), lock(inside(root, ".workspace.lock")):
        state = status(root)
        if resume:
            source, selection = state.get("source"), state.get("selected", [])
        if not source:
            raise ValueError("Supply a source or start a download before resuming")
        aid = source_id(source)
        if state.get("source") and source_id(state["source"]) != aid:
            raise ValueError("This novel workspace is already associated with a different Wenku8 title")
        if not preview and not selection:
            raise ValueError("Select at least one catalogue volume")
        base = f"{SITE}/novel/{aid // 1000}/{aid}/index.htm"
        fetcher = Fetcher(RateLimiter(cfg, inside(library(), ".wenku8-rate.json")), {HOST, IMAGE_HOST})
        cache = Cache(inside(root, "cache"), cfg["cacheEnabled"])
        try:
            _, detail = cache.get("metadata", f"{SITE}/book/{aid}.htm", ".html", fetcher.get, details, not refresh)
            info = details(detail)
            _, toc = cache.get("metadata", base, ".html", fetcher.get, lambda data: catalogue(data, base), not refresh)
            volumes = catalogue(toc, base)
            if preview:
                return {"novel": info, "volumes": volumes}
            if set(selection) - {v["id"] for v in volumes if v["chapters"]}:
                raise ValueError("Selected volume is missing from the source catalogue")
            state.update(source=base, selected=list(selection), stopped=None)
            write_json(state_path, state)
            book = metadata(root)
            if not book["titleExplicit"] and book["title"] == book["id"]:
                book["title"] = info["title"]
            book["author"] = book["author"] or info["author"]
            book["source"] = {"provider": "wenku8", "novelId": str(aid), "url": base}
            write_json(inside(root, "metadata.json"), book)
            map_path = inside(root, "source-map.json")
            mapping = read_json(map_path) if map_path.exists() else {}
            for volume in volumes:
                if volume["id"] not in selection:
                    continue
                for number, chapter in enumerate(volume["chapters"], 1):
                    url = chapter["url"]
                    path, data = cache.get("chapters", url, ".html", fetcher.get,
                                           lambda blob: parse(blob, chapter["title"], strict=True), not refresh)
                    parsed = parse(data, chapter["title"], strict=True).chapters[0]
                    key = path.relative_to(root).as_posix()
                    record = {"volume": volume["id"], "volumeTitle": volume["title"],
                              "volumeOrder": int(volume["id"]), "chapterOrder": number,
                              "chapterTitle": chapter["title"], "url": url}
                    record["images"] = dict(mapping.get(key, {}).get("images", {}))
                    mapping[key] = record
                    write_json(map_path, mapping)
                    state.setdefault("completed", {})[url] = key
                    write_json(state_path, state)
                    if config["processing"]["includeIllustrations"]:
                        from ..exporters.epub_exporter import image_type
                        for illustration in parsed.illustrations:
                            raw = illustration["source"]
                            target = urljoin(url, raw)
                            image, _ = cache.get("images", target, ".image", fetcher.get, image_type, not refresh)
                            record["images"][raw] = image.relative_to(root).as_posix()
                            write_json(map_path, mapping)
            return state
        except (ValueError, OSError) as exc:
            if not preview:
                state.update(source=base, selected=list(selection), stopped=str(exc))
                write_json(state_path, state)
            raise
        finally:
            fetcher.close()
