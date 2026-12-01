from datetime import datetime, timezone
from .citations import validate
from ..utils.locking import lock
from ..utils.hashing import digest
from ..utils.paths import atomic, identifier, inside, read_json, write_json

CATEGORIES = {
    "character": "knowledge/characters", "relationships": "knowledge/relationships",
    "timeline": "knowledge/timeline", "glossary": "knowledge/glossary",
    "chapter-summary": "knowledge/summaries/chapters",
    "volume-summary": "knowledge/summaries/volumes", "analysis": "analysis",
}


def load(root, category, name, retrieval):
    path = inside(root, CATEGORIES[category], identifier(name) + ".json")
    if not path.exists():
        return None
    record = read_json(path)
    if not record["evidence"] or not all(retrieval.valid_evidence(row) for row in record["evidence"]):
        return None
    document = path.with_suffix(".md")
    if not document.is_file() or digest(inside(path.parent, document.name).read_bytes()) != record.get("documentHash"):
        return None
    return record


def save(root, category, name, content, evidence, retrieval, replace=False):
    path = inside(root, CATEGORIES[category], identifier(name) + ".json")
    if not content.strip() or not evidence or not all(retrieval.valid_evidence(row) for row in evidence):
        raise ValueError("Knowledge requires current, permitted evidence")
    evidence = list({row["citation"]: row for row in evidence}.values())
    citations = [row["citation"] for row in evidence]
    validate(content, citations)
    rendered = (content.rstrip() + "\n").encode()
    record = {
        "updatedAt": datetime.now(timezone.utc).isoformat(), "verification": "citations checked; interpretation unreviewed",
        "readingRange": [{"chapterId": r["chapterId"], "paragraph": r["paragraphNumber"]} for r in evidence],
        "evidence": [{k: r[k] for k in ("chapterId", "sourceHash", "paragraphNumber", "citation")} for r in evidence],
        "document": path.with_suffix(".md").name,
        "documentHash": digest(rendered),
        "uncertainty": "See the analysis and uncertainty sections of the document.",
    }
    with lock(inside(root, ".workspace.lock")):
        document = inside(path.parent, record["document"])
        if (path.exists() or document.exists()) and not replace:
            raise ValueError("Knowledge exists. Authorise replacement explicitly")
        record["content"] = content
        atomic(document, rendered)
        write_json(path, record)
    return {"path": str(document.relative_to(root)), "citations": citations}
