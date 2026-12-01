from collections import Counter
import sqlite3
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError

from .database.connection import connect, has_fts
from .database.indexer import signature
from .exporters.epub_exporter import validate as validate_epub
from .processor import chapter_text, chapters, metadata, sources
from .progress import limits, read
from .retrieval.search import Retrieval
from .knowledge.citations import validate as validate_citations
from .utils.hashing import digest
from .utils.paths import inside, read_json


def validate(root, config):
    issues = []

    def check(label, callback):
        try:
            return callback()
        except (ValueError, OSError, KeyError, AttributeError, IndexError, TypeError, sqlite3.Error, BadZipFile, ParseError) as exc:
            issues.append(f"{label}: {exc}")
            return None

    book = check("Novel metadata", lambda: metadata(root))
    if not isinstance(book, dict) or not isinstance(book.get("volumes"), list) or not {"id", "title", "author"} <= book.keys():
        return [*issues, "Invalid novel metadata"]
    state = check("Processing state", lambda: read_json(inside(root, "processing-state.json"))) or {}
    issues.extend(f"Unprocessed source {key}: {message}" for key, message in state.get("failures", {}).items())
    mapped = check("Source map", lambda: sources(root)) or {}
    issues.extend(f"Source has not been processed: {key}" for key in mapped.keys() - state.get("sources", {}).keys()
                  if key not in state.get("failures", {}))
    for key, record in state.get("sources", {}).items():
        def source_hash():
            source = inside(root, key)
            if not any(source.is_relative_to(inside(root, parent)) for parent in ("original", "cache/chapters")):
                raise ValueError("Invalid source path")
            if digest(source.read_bytes()) != record["sourceHash"]:
                issues.append(f"Source bytes changed since processing: {key}")
        check(key, source_hash)
    progress = check("Reading progress", lambda: read(root))
    if progress:
        check("Reading boundary", lambda: limits(book, progress))
    if progress:
        safe = check("Spoiler filtering", lambda: Retrieval(root, config))
        if safe and config["analysis"]["spoilerProtection"] and progress["spoilerProtection"]:
            for cid, count in safe.allowed.items():
                if count and len(safe.read_chapter(cid, count + 1, count + 1)):
                    issues.append(f"Spoiler boundary exceeded: {cid}")
    retrieval = check("Knowledge references", lambda: Retrieval(root, config, override=True))
    content = Counter()
    ids = Counter()
    orders = []

    def chapter_checks():
        for v in book["volumes"]:
            orders.append(v["readingOrder"])
            order = [c["readingOrder"] for c in v["chapters"]]
            if order != sorted(set(order)) or any(type(n) is not int or n < 1 for n in order):
                issues.append(f"Invalid chapter order in volume {v['id']}")
        if orders != sorted(set(orders)) or any(type(n) is not int or n < 1 for n in orders):
            issues.append("Invalid volume order")
        for v, c in chapters(book):
            cid = c["id"]
            ids[cid] += 1
            if c["volumeId"] != v["id"]:
                issues.append(f"Invalid volume reference: {cid}")
            if not check(cid, lambda: inside(root, c["sourcePath"]).is_file()):
                issues.append(f"Missing original source: {cid}")
            text = check(cid, lambda: chapter_text(root, c))
            if text:
                content[tuple(text)] += 1
            elif text == [] and not c.get("illustrations"):
                issues.append(f"Empty chapter: {cid}")
        issues.extend(f"Duplicate chapter ID: {key}" for key, count in ids.items() if count > 1)
        if any(count > 1 for count in content.values()):
            issues.append("Duplicate chapter content detected")
    check("Chapter metadata", chapter_checks)

    def database():
        with connect(root, read=True) as conn:
            if conn.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or conn.execute("PRAGMA foreign_key_check").fetchone():
                issues.append("SQLite integrity or foreign-key check failed")
            row = conn.execute("SELECT signature FROM index_state").fetchone()
            if not row or row[0] != signature(book):
                issues.append("Stale search index. Run index --rebuild")
            for _, c in chapters(book):
                actual = [r[0] for r in conn.execute("SELECT content FROM paragraphs WHERE chapter_id=? ORDER BY paragraph_number", (c["id"],))]
                expected = check(c["id"], lambda: chapter_text(root, c))
                if actual != expected:
                    issues.append(f"Index paragraph mismatch: {c['id']}")
            full_text = has_fts(conn)
            if full_text:
                # The FTS integrity command compares the index against its external content
                # table. Use an in-memory copy so validation leaves the live index read-only.
                from contextlib import closing
                with closing(sqlite3.connect(":memory:")) as inspection:
                    conn.backup(inspection)
                    inspection.execute("INSERT INTO paragraphs_fts(paragraphs_fts, rank) VALUES('integrity-check', 1)")
    if inside(root, "index/search.db").exists() or config["processing"]["generateSearchIndex"]:
        check("Search index", database)
    for path in inside(root, "exports/epub").glob("*.epub"):
        check(path.name, lambda: validate_epub(inside(root, path.relative_to(root)).read_bytes()))
    if retrieval:
        for folder in ("knowledge", "analysis"):
            for path in inside(root, folder).rglob("*.json"):
                def knowledge():
                    record = read_json(inside(root, path.relative_to(root)))
                    evidence = [r for a in record for r in a["evidence"]] if isinstance(record, list) else record["evidence"]
                    if not evidence or not all(retrieval.valid_evidence(r) for r in evidence):
                        issues.append(f"Invalid or stale knowledge citations: {path.relative_to(root)}")
                    if isinstance(record, dict):
                        markdown = inside(root, path.with_suffix(".md").relative_to(root)).read_bytes()
                        if digest(markdown) != record.get("documentHash"):
                            issues.append(f"Knowledge document changed since citation verification: {path.relative_to(root)}")
                        validate_citations(markdown.decode("utf-8"), [r["citation"] for r in evidence])
                check(path.name, knowledge)
    if config["llm"]["enabled"]:
        from .llm.factory import key
        if not config["llm"]["model"] or not key():
            issues.append("Gemini enabled without a selected model or GEMINI_API_KEY")
    return issues
