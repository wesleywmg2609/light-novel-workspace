from .connection import trigram
from .schema import SCHEMA, FTS, VERSION


def migrate(conn):
    version = conn.execute("PRAGMA user_version").fetchone()[0]
    if version == VERSION:
        return
    if version != 0:
        raise ValueError(f"Unsupported index version: {version}. Rebuild the index")
    fts = FTS if trigram(conn) else ""
    conn.executescript(f"BEGIN; {SCHEMA} {fts} PRAGMA user_version = {VERSION}; COMMIT;")
