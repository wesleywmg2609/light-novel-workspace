import json
import os
import tempfile
from pathlib import Path

from .connection import connect, has_fts
from .migrations import migrate
from ..processor import metadata, chapters, chapter_text
from ..utils.hashing import digest
from ..utils.locking import lock
from ..utils.paths import inside, read_json, write_json


def signature(book):
    return digest(json.dumps(book["volumes"], sort_keys=True).encode())


def update(root, rebuild=False):
    db = inside(root, "index/search.db")
    db.parent.mkdir(parents=True, exist_ok=True)
    with lock(inside(root, ".workspace.lock")):
        book = metadata(root)
        if rebuild or not db.exists():
            handle = tempfile.NamedTemporaryFile(dir=db.parent, suffix=".db", delete=False)
            handle.close()
            path = Path(handle.name)
            try:
                result = update_database(root, path, book)
                os.replace(path, db)
            finally:
                path.unlink(missing_ok=True)
        else:
            result = update_database(root, db, book)
        state_path = inside(root, "processing-state.json")
        state = read_json(state_path)
        state["index"] = signature(book)
        write_json(state_path, state)
        return result


def update_database(root, path, book):
    with connect(root, path=path) as conn:
        migrate(conn)
        old = dict(conn.execute("SELECT id, content_hash FROM chapters"))
        current = {c["id"] for _, c in chapters(book)}
        with conn:
            conn.executemany("DELETE FROM chapters WHERE id=?", ((cid,) for cid in old.keys() - current))
            for volume in book["volumes"]:
                conn.execute("""INSERT INTO volumes VALUES (?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET title=excluded.title, volume_number=excluded.volume_number,
                    reading_order=excluded.reading_order""",
                             (volume["id"], volume["title"], volume["volumeNumber"], volume["readingOrder"]))
            changed = 0
            for _, c in chapters(book):
                conn.execute("""INSERT INTO chapters VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(id) DO UPDATE SET volume_id=excluded.volume_id, title=excluded.title,
                    reading_order=excluded.reading_order, source_path=excluded.source_path,
                    processed_path=excluded.processed_path, content_hash=excluded.content_hash""",
                             (c["id"], c["volumeId"], c["title"], c["readingOrder"], c["sourcePath"],
                              c["processedPath"], c["contentHash"]))
                if old.get(c["id"]) != c["contentHash"]:
                    text = chapter_text(root, c)
                    conn.execute("DELETE FROM paragraphs WHERE chapter_id=?", (c["id"],))
                    conn.executemany("INSERT INTO paragraphs(chapter_id,paragraph_number,content) VALUES (?,?,?)",
                                     ((c["id"], i, p) for i, p in enumerate(text, 1)))
                    changed += 1
            conn.execute("DELETE FROM volumes WHERE id NOT IN (SELECT volume_id FROM chapters)")
            conn.execute("DELETE FROM index_state")
            conn.execute("INSERT INTO index_state VALUES (?)", (signature(book),))
        return {"changedChapters": changed, "chapters": len(current), "fts5Trigram": has_fts(conn)}
