from dataclasses import dataclass
from typing import Callable


@dataclass
class Tool:
    name: str
    description: str
    fields: dict
    required: tuple
    handler: Callable
    category: str = "read"

    def schema(self):
        kinds = {str: "string", int: "integer", bool: "boolean", list: "array"}
        properties = {k: {"type": kinds[t]} for k, t in self.fields.items()}
        for prop in properties.values():
            if prop["type"] == "array":
                prop["items"] = {"type": "string"}
        return {"name": self.name, "description": self.description,
                "parameters": {"type": "object", "properties": properties,
                               "required": list(self.required), "additionalProperties": False}}


def registry(session):
    from .. import importer, processor, progress, validator
    from ..database import indexer
    from ..exporters import export
    from ..knowledge import manager
    root, cfg = session.root, session.config

    def library_view():
        r = session.retrieval
        return [{"id": v["id"], "title": v["title"],
                 "chapters": [{"id": c["id"], "title": c["title"]} for c in v["chapters"]
                              if r.allowed.get(c["id"], 0)]}
                for v in r.book["volumes"] if any(r.allowed.get(c["id"], 0) for c in v["chapters"])]

    def read_chapter(chapter, start=1, end=None):
        return session.passages(session.retrieval.read_chapter(chapter, start, end))

    def knowledge(category, name):
        record = manager.load(root, category, name, session.retrieval)
        if record is None:
            return {"available": False}
        return {"available": True, "content": record["content"],
                **session.passages([p for ref in record["evidence"] for p in session.retrieval.read_chapter(
                    ref["chapterId"], ref["paragraphNumber"], ref["paragraphNumber"])])}

    def update_progress(**changes):
        value = progress.update(root, changes)
        session.progress_changed = True
        return {k: v for k, v in value.items() if k != "readSources"}

    def save(category, name, content):
        return manager.save(root, category, name, content, list(session.evidence.values()), session.retrieval)

    tools = [
        Tool("list_novels", "List installed novel IDs", {}, (), lambda: {"novels": importer.list_novels()}),
        Tool("status", "Show active novel ID and title", {}, (),
             lambda: {k: session.retrieval.book[k] for k in ("id", "title", "author", "contentLanguage")}),
        Tool("list_volumes", "List permitted volumes and chapters", {}, (), lambda: {"volumes": library_view()}),
        Tool("list_chapters", "List permitted chapters in a volume", {"volume": str}, ("volume",),
             lambda volume: {"chapters": next((v["chapters"] for v in library_view() if v["id"] == volume), [])}),
        Tool("search_novel", "Find exact terms and context in the permitted reading range",
             {"query": str, "volume": str, "chapter": str, "from_volume": str, "through_volume": str},
             ("query",), session.search),
        Tool("read_chapter", "Read permitted passages from a chapter", {"chapter": str, "start": int, "end": int},
             ("chapter",), read_chapter),
        Tool("read_context", "Read nearby paragraphs around a permitted location",
             {"chapter": str, "paragraph": int}, ("chapter", "paragraph"),
             lambda chapter, paragraph: read_chapter(chapter, max(1, paragraph - 3), paragraph + 3)
             if 1 <= paragraph <= session.retrieval.allowed.get(chapter, 0) else {"passages": []}),
        Tool("get_knowledge", "Read a current knowledge record within the permitted range",
             {"category": str, "name": str}, ("category", "name"), knowledge),
        Tool("get_progress", "Read saved progress", {}, (),
             lambda: {k: v for k, v in session.retrieval.progress.items() if k != "readSources"}),
        Tool("update_progress", "Update progress after user confirmation",
             {"currentVolume": str, "currentChapterId": str, "currentParagraph": int, "completedVolumes": list},
             (), update_progress, "write"),
        Tool("process_novel", "Process source files already in the active novel",
             {}, (), lambda: process(root, cfg, processor, indexer), "write"),
        Tool("index_novel", "Refresh the active novel search index", {}, (), lambda: indexer.update(root), "write"),
        Tool("export_novel", "Export permitted complete chapters as TXT or EPUB",
             {"format": str}, ("format",),
             lambda format: {"files": export(root, cfg, format, allowed=session.retrieval.allowed,
                                             snapshot=session.retrieval.book["volumes"])}, "write"),
        Tool("validate_novel", "Count integrity findings in the active novel", {}, (),
             lambda: {"issues": len(validator.validate(root, cfg))}),
        Tool("save_knowledge", "Save a cited analysis or knowledge record under a new name",
             {"category": str, "name": str, "content": str}, ("category", "name", "content"), save, "write"),
    ]
    if session.download_tools and cfg["download"]["enabled"]:
        from ..providers.wenku8 import run

        def download(source=None, volumes=(), preview=False, resume=False):
            output = run(root, cfg, source=source, selection=volumes, preview=preview, resume=resume,
                         network=True, policy=True)
            if preview:
                return {"volumes": [{"id": v["id"], "chapterCount": len(v["chapters"])}
                                    for v in output["volumes"]]}
            return {"cachedChapters": len(output["completed"])}

        tools += [
            Tool("preview_download", "Preview the counts and volume IDs for a permitted source",
                 {"source": str}, ("source",), lambda source: download(source, preview=True), "network"),
            Tool("download_volumes", "Cache selected volumes from a permitted source",
                 {"source": str, "volumes": list}, ("source", "volumes"), download, "network"),
            Tool("resume_download", "Resume the last authorised download",
                 {}, (), lambda: download(resume=True), "network"),
        ]
    return tools


def process(root, config, processor, indexer):
    result = processor.process(root, config["processing"])
    if config["processing"]["generateSearchIndex"]:
        indexer.update(root)
    return {"volumes": result["volumes"], "chapters": result["chapters"],
            "failedSources": len(result["failures"])}

