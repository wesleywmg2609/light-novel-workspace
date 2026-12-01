VERSION = 1

SCHEMA = """
CREATE TABLE volumes (
    id TEXT PRIMARY KEY, title TEXT NOT NULL, volume_number TEXT,
    reading_order INTEGER NOT NULL
);
CREATE TABLE chapters (
    id TEXT PRIMARY KEY, volume_id TEXT NOT NULL REFERENCES volumes(id) ON DELETE CASCADE,
    title TEXT NOT NULL, reading_order INTEGER NOT NULL, source_path TEXT NOT NULL,
    processed_path TEXT NOT NULL, content_hash TEXT NOT NULL
);
CREATE TABLE paragraphs (
    id INTEGER PRIMARY KEY, chapter_id TEXT NOT NULL REFERENCES chapters(id) ON DELETE CASCADE,
    paragraph_number INTEGER NOT NULL, content TEXT NOT NULL,
    UNIQUE(chapter_id, paragraph_number)
);
CREATE TABLE index_state (signature TEXT NOT NULL);
"""

FTS = """
CREATE VIRTUAL TABLE paragraphs_fts USING fts5(
    content, content='paragraphs', content_rowid='id', tokenize='trigram'
);
CREATE TRIGGER paragraph_insert AFTER INSERT ON paragraphs BEGIN
    INSERT INTO paragraphs_fts(rowid, content) VALUES(new.id, new.content);
END;
CREATE TRIGGER paragraph_delete AFTER DELETE ON paragraphs BEGIN
    INSERT INTO paragraphs_fts(paragraphs_fts, rowid, content) VALUES('delete', old.id, old.content);
END;
CREATE TRIGGER paragraph_update AFTER UPDATE ON paragraphs BEGIN
    INSERT INTO paragraphs_fts(paragraphs_fts, rowid, content) VALUES('delete', old.id, old.content);
    INSERT INTO paragraphs_fts(rowid, content) VALUES(new.id, new.content);
END;
"""
