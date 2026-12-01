from ..database.connection import connect, has_fts
from ..database.indexer import signature
from ..knowledge.citations import citation
from ..processor import chapter_paragraphs, chapters, metadata
from ..progress import read
from ..utils.paths import inside, read_json
from .spoiler_filter import permitted


class Retrieval:
    def __init__(self, root, config, override=False):
        self.root = root
        self.config = config["search"]
        self.book = metadata(root)
        self.progress = read(root)
        self.allowed = permitted(self.book, self.progress, config["analysis"]["spoilerProtection"], override)
        self.chapters = {c["id"]: (v, c) for v, c in chapters(self.book)}

    def row(self, v, c, n, text, line):
        return {"novelId": self.book["id"], "volumeId": v["id"], "volumeTitle": v["title"],
                "chapterId": c["id"], "chapterTitle": c["title"], "paragraphNumber": n,
                "text": text, "sourcePath": c["processedPath"], "sourceLine": line, "sourceUrl": c["sourceUrl"],
                "citation": citation(self.book["id"], v["id"], c["id"], n), "sourceHash": c["contentHash"]}

    def read_chapter(self, chapter, start=1, end=None, volume=None):
        if type(start) is not int or start < 1 or end is not None and (type(end) is not int or end < start):
            raise ValueError("Invalid paragraph range")
        if chapter not in self.allowed or not self.allowed[chapter]:
            return []
        v, c = self.chapters[chapter]
        if volume is not None and v["id"] != volume:
            return []
        maximum = self.allowed[chapter]
        paragraphs, line = chapter_paragraphs(self.root, c)
        line += sum(text.count("\n") + 2 for text in paragraphs[:start - 1])
        rows = []
        for n, text in enumerate(paragraphs[start - 1:min(end or maximum, maximum)], start):
            rows.append(self.row(v, c, n, text, line))
            line += text.count("\n") + 2
        return rows

    def terms(self, query):
        path = inside(self.root, "knowledge/aliases.json")
        terms = {query}
        if path.is_file():
            for entry in read_json(path):
                aliases = entry.get("names", [])
                refs = entry.get("evidence", [])
                if query.casefold() in {name.casefold() for name in aliases} and refs and all(
                    self.valid_evidence(ref) for ref in refs
                ):
                    terms.update(name for name in aliases if name.strip())
        return sorted(terms)

    def valid_evidence(self, row):
        if not isinstance(row, dict):
            return False
        cid, n = row.get("chapterId"), row.get("paragraphNumber")
        if not isinstance(cid, str) or type(n) is not int or not 1 <= n <= self.allowed.get(cid, 0):
            return False
        v, c = self.chapters[cid]
        return (row.get("sourceHash") == c["contentHash"]
                and row.get("citation") == citation(self.book["id"], v["id"], cid, n))

    def search(self, query, volume=None, chapter=None, limit=None, from_volume=None, through_volume=None):
        query = query.strip()
        if not query:
            raise ValueError("Search requires a nonempty query")
        if limit is not None and (type(limit) is not int or limit < 1):
            raise ValueError("Search limit must be positive")
        limit = min(limit if limit is not None else self.config["maxResults"], self.config["maxResults"])
        orders = {v["id"]: v["readingOrder"] for v in self.book["volumes"]}
        for vid in (volume, from_volume, through_volume):
            if vid is not None and vid not in orders:
                raise ValueError(f"Unknown volume: {vid}")
        low, high = orders.get(from_volume, 0), orders.get(through_volume, float("inf"))
        if low > high:
            raise ValueError("Reading-range bounds are reversed")
        allowed = [(cid, n) for cid, n in self.allowed.items() if n > 0
                   and (chapter is None or chapter == cid)
                   and (volume is None or self.chapters[cid][0]["id"] == volume)
                   and low <= self.chapters[cid][0]["readingOrder"] <= high]
        if not allowed:
            return []
        results = {}
        with connect(self.root, read=True) as conn, conn:
            conn.execute("BEGIN")
            current = conn.execute("SELECT signature FROM index_state").fetchone()
            if current is None or current[0] != signature(self.book):
                raise ValueError("Search index is stale. Run the index command")
            conn.execute("CREATE TEMP TABLE permitted(chapter_id TEXT PRIMARY KEY, maximum INT)")
            conn.executemany("INSERT INTO permitted VALUES (?, ?)", allowed)
            fts = has_fts(conn)
            for term in self.terms(query):
                use_fts = fts and len(term) >= 3
                if len(term) < 3 and not self.config["shortQueryFallback"]:
                    continue
                join = "JOIN paragraphs_fts ON paragraphs_fts.rowid=p.id" if use_fts else ""
                score = "bm25(paragraphs_fts)" if use_fts else "0"
                where = "paragraphs_fts MATCH ?" if use_fts else "instr(lower(p.content), lower(?)) > 0"
                parameter = '"' + term.replace('"', '""') + '"' if use_fts else term
                sql = f"""SELECT p.chapter_id,p.paragraph_number,p.content,{score} AS score
                    FROM paragraphs p JOIN permitted a ON a.chapter_id=p.chapter_id
                    JOIN chapters c ON c.id=p.chapter_id JOIN volumes v ON v.id=c.volume_id {join}
                    WHERE p.paragraph_number<=a.maximum AND {where}
                    ORDER BY score,v.reading_order,c.reading_order,p.paragraph_number LIMIT ?"""
                for row in conn.execute(sql, (parameter, limit)):
                    key = row["chapter_id"], row["paragraph_number"]
                    if key not in results or row["score"] < results[key]["score"]:
                        results[key] = row
        def sort_key(item):
            (cid, number), row = item
            v, c = self.chapters[cid]
            return row["score"], v["readingOrder"], c["readingOrder"], number

        response = []
        for (cid, number), row in sorted(results.items(), key=sort_key)[:limit]:
            window = self.config["contextParagraphs"]
            start = max(1, number - window)
            context = self.read_chapter(cid, start, number + window)
            match = context[number - start]
            if match["text"] != row["content"]:
                raise ValueError("Search paragraph differs from canonical text. Rebuild the index")
            response.append({**match, "context": context})
        return response
