from collections import defaultdict
import json
import re

from .providers.local import EXTENSIONS, LocalProvider
from .utils.hashing import digest
from .utils.locking import lock
from .utils.paths import atomic, identifier, inside, read_json, write_json

PARSER_VERSION = 2


def metadata(root):
    return read_json(inside(root, "metadata.json"))


def chapters(book):
    for volume in book["volumes"]:
        for chapter in volume["chapters"]:
            yield volume, chapter


def chapter_text(root, chapter):
    paragraphs, _ = chapter_paragraphs(root, chapter)
    return paragraphs


def chapter_paragraphs(root, chapter):
    processed = inside(root, "processed")
    path = inside(root, chapter["processedPath"])
    if not path.is_relative_to(processed):
        raise ValueError("Canonical chapter path leaves processed/")
    data = path.read_bytes()
    if digest(data) != chapter["contentHash"]:
        raise ValueError(f"Canonical content hash mismatch: {chapter['id']}")
    heading, separator, body = data.decode("utf-8").partition("\n\n")
    paragraphs = body.removesuffix("\n").split("\n\n") if body.removesuffix("\n") else []
    if not separator or len(paragraphs) != chapter["paragraphCount"]:
        raise ValueError(f"Invalid canonical paragraphs: {chapter['id']}")
    return paragraphs, heading.count("\n") + 3


def natural(value):
    return tuple((0, int(part)) if part.isdecimal() else (1, part.casefold())
                 for part in re.split(r"([0-9]+)", value))


def sources(root):
    original = inside(root, "original")
    mapping = inside(root, "source-map.json")
    records = read_json(mapping) if mapping.exists() else {}
    for path in original.rglob("*"):
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            key = path.relative_to(root).as_posix()
            volume = path.relative_to(original).parts[1] if len(path.relative_to(original).parts) > 2 else "1"
            records.setdefault(key, {"volume": volume})
    return records


def process(root, config):
    with lock(inside(root, ".workspace.lock")):
        return _process(root, config)


def _process(root, config):
    book = metadata(root)
    state_path = inside(root, "processing-state.json")
    state = read_json(state_path)
    previous = {v["id"]: v for v in book["volumes"]}
    old_sources = defaultdict(list)
    for _, chapter in chapters(book):
        old_sources[chapter["sourcePath"]].append(chapter)
    provider = LocalProvider(config)
    records = sources(root)
    by_volume = defaultdict(list)
    for key, mapping in records.items():
        by_volume[identifier(mapping["volume"])].append((key, mapping))
    volume_orders = {}
    for volume, entries in by_volume.items():
        explicit = {item["volumeOrder"] for _, item in entries if item.get("volumeOrder") is not None}
        if len(explicit) > 1:
            raise ValueError(f"Conflicting reading orders for volume {volume}")
        if explicit:
            volume_orders[volume] = explicit.pop()
        elif volume in previous:
            volume_orders[volume] = previous[volume]["readingOrder"]
    if len(set(volume_orders.values())) != len(volume_orders):
        raise ValueError("Duplicate volume reading order")
    next_order = max(volume_orders.values(), default=0) + 1
    for volume in sorted(by_volume, key=natural):
        if volume not in volume_orders:
            volume_orders[volume] = next_order
            next_order += 1
    state["failures"] = {}
    next_sources = {}
    output = []
    for volume in sorted(by_volume, key=volume_orders.get):
        entries = by_volume[volume]
        titles = {mapping["volumeTitle"] for _, mapping in entries if mapping.get("volumeTitle")}
        if len(titles) > 1:
            raise ValueError(f"Conflicting titles for volume {volume}")
        title = " ".join(next(iter(titles), previous.get(volume, {}).get("title", f"Volume {volume}")).splitlines())
        volume_dir = f"processed/volume-{volume}"
        rows = []
        used_orders = set()
        cursor = 1
        ordered = sorted(entries, key=lambda item: (item[1].get("chapterOrder") is None,
                                                     item[1].get("chapterOrder") or 0, natural(item[0])))
        for key, mapping in ordered:
            try:
                path = inside(root, key)
                if not any(path.is_relative_to(inside(root, parent)) for parent in ("original", "cache/chapters")):
                    raise ValueError("Source must live under original/ or cache/chapters/")
                data = path.read_bytes()
                fingerprint = digest(data + json.dumps([PARSER_VERSION, config["chapterHeadingPattern"],
                                                         mapping, title], sort_keys=True).encode())
                cached = old_sources[key]
                if (config["skipUnchangedFiles"] and cached and state["sources"].get(key, {}).get("hash") == fingerprint
                        and all(inside(root, c["processedPath"]).is_file() for c in cached)):
                    fresh = [dict(c) for c in cached]
                else:
                    parsed = provider.parse(path, data, mapping.get("chapterTitle") or path.stem, mapping.get("single", False))
                    if parsed.title and not book["titleExplicit"] and book["title"] == book["id"]:
                        book["title"] = parsed.title
                    book["author"] = book["author"] or parsed.author
                    book["contentLanguage"] = book["contentLanguage"] or parsed.language
                    fresh = []
                    for chapter in parsed.chapters:
                        if not chapter.paragraphs and not chapter.illustrations:
                            raise ValueError(f"Empty chapter: {chapter.title}")
                        cid = digest((key + "\0" + chapter.key).encode())[:20]
                        display = " ".join((mapping.get("chapterTitle") or chapter.title).splitlines())
                        body = ("\n".join((title, display)) + "\n\n" + "\n\n".join(chapter.paragraphs) + "\n").encode()
                        hash_ = digest(body)
                        dest = f"{volume_dir}/{cid}-{hash_[:16]}.txt"
                        target = inside(root, dest)
                        if not target.exists() or target.read_bytes() != body:
                            atomic(target, body)
                        for image in chapter.illustrations:
                            if image["source"] in mapping.get("images", {}):
                                image["cachedPath"] = mapping["images"][image["source"]]
                        fresh.append({"id": cid, "volumeId": volume, "title": display,
                                      "sourcePath": key, "sourceUrl": mapping.get("url"),
                                      "sourceKey": chapter.key, "processedPath": dest, "contentHash": hash_,
                                      "paragraphCount": len(chapter.paragraphs),
                                      "paragraphIds": [f"P{i:03d}" for i in range(1, len(chapter.paragraphs) + 1)],
                                      "illustrations": chapter.illustrations, "status": "processed"})
                next_sources[key] = {"hash": fingerprint, "sourceHash": digest(data), "parserVersion": PARSER_VERSION}
            except (OSError, UnicodeError, ValueError) as exc:
                state["failures"][key] = str(exc)
                fresh = [dict(c) for c in old_sources[key]]
                if key in state["sources"]:
                    next_sources[key] = state["sources"][key]
            start = mapping.get("chapterOrder") or cursor
            for order, chapter in enumerate(fresh, start):
                if order in used_orders:
                    raise ValueError(f"Overlapping chapter reading orders in volume {volume}")
                used_orders.add(order)
                chapter["readingOrder"] = order
            cursor = max(cursor, start + len(fresh))
            rows.extend(fresh)
        if not rows:
            continue
        volume_data = {"id": volume, "title": title, "volumeNumber": volume if re.fullmatch(r"\d+(?:\.\d+)?", volume) else None,
                       "readingOrder": volume_orders[volume], "sources": [key for key, _ in entries],
                       "status": "partial" if any(key in state["failures"] for key, _ in entries) else "processed",
                       "chapters": sorted(rows, key=lambda row: row["readingOrder"])}
        write_json(inside(root, volume_dir, "metadata.json"), volume_data)
        output.append(volume_data)
    book["volumes"] = output
    state["sources"] = next_sources
    write_json(inside(root, "metadata.json"), book)
    write_json(state_path, state)
    return {"volumes": len(output), "chapters": sum(len(v["chapters"]) for v in output),
            "failures": state["failures"]}
