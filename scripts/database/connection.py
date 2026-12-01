import sqlite3
from contextlib import contextmanager
from ..utils.paths import inside


@contextmanager
def connect(root, *, path=None, read=False):
    path = path or inside(root, "index/search.db")
    conn = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True) if read else sqlite3.connect(path)
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        yield conn
    finally:
        conn.close()


def trigram(conn):
    try:
        conn.execute("CREATE VIRTUAL TABLE temp.fts_probe USING fts5(content, tokenize='trigram')")
    except sqlite3.OperationalError:
        return False
    conn.execute("DROP TABLE temp.fts_probe")
    return True


def has_fts(conn):
    return conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'paragraphs_fts'").fetchone() is not None
