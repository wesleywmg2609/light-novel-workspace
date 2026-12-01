import argparse
import json
import sqlite3
import sys
from pathlib import Path

from . import config, importer, processor, progress, validator
from .database import indexer
from .database.connection import trigram
from .exporters import export
from .knowledge import manager
from .knowledge.citations import PATTERN
from .knowledge.templates import WORKFLOWS, instructions
from .retrieval.search import Retrieval
from .utils.paths import inside, read_json


def parser():
    cli = argparse.ArgumentParser(description="Manage and analyse a private light novel library")
    cli.add_argument("--config", type=Path, help="Use an alternate config JSON")
    cmds = cli.add_subparsers(dest="command", required=True)

    def command(name, help_, novel=True, spoilers=False):
        sub = cmds.add_parser(name, help=help_, description=help_)
        if novel:
            sub.add_argument("--novel", required=True, help="Stable novel ID")
        if spoilers:
            sub.add_argument("--allow-spoilers", action="store_true", help="Permit unread content for this request")
        return sub

    command("init", "Initialise the local library and check SQLite capabilities", False)
    command("list", "List novel IDs", False)
    sub = command("add", "Create a private workspace for a novel", False)
    sub.add_argument("--novel", help="Stable ID. Prompts if omitted")
    sub.add_argument("--title")
    sub.add_argument("--author", default="")
    sub.add_argument("--language", default="", help="Language of the imported text")
    sub.add_argument("--original-language", default="", help="Language of the original work")
    command("status", "Show chapter IDs, progress and processing status", spoilers=True)
    sub = command("import", "Copy and process a source or scan the originals already supplied")
    sub.add_argument("--source", type=Path)
    sub.add_argument("--volume", default="1")
    sub.add_argument("--volume-title")
    sub.add_argument("--volume-order", type=int)
    sub.add_argument("--chapter-order", type=int, help="Start position within the volume")
    sub.add_argument("--single-chapter", action="store_true", help="Treat an ambiguous TXT file as one chapter")
    command("process", "Refresh canonical chapters from their sources")
    sub = command("index", "Refresh the SQLite index from canonical chapter TXT")
    sub.add_argument("--rebuild", action="store_true", help="Replace a missing, stale or corrupted index")
    sub = command("search", "Find relevant permitted paragraphs", spoilers=True)
    sub.add_argument("--query", required=True)
    sub.add_argument("--volume")
    sub.add_argument("--chapter")
    sub.add_argument("--from-volume")
    sub.add_argument("--through-volume")
    sub.add_argument("--limit", type=int)
    sub = command("read", "Read a permitted chapter or paragraph range", spoilers=True)
    sub.add_argument("--chapter", required=True)
    sub.add_argument("--start", type=int, default=1)
    sub.add_argument("--end", type=int)
    sub = command("progress", "Inspect or update the saved reading boundary")
    sub.add_argument("--volume")
    sub.add_argument("--chapter")
    sub.add_argument("--paragraph", type=int, help="Last read paragraph (0 means none in this chapter)")
    sub.add_argument("--completed", nargs="*", help="Replace the list of completed volume IDs")
    protect = sub.add_mutually_exclusive_group()
    protect.add_argument("--enable-protection", dest="protect", action="store_true", default=None)
    protect.add_argument("--disable-protection", dest="protect", action="store_false")
    sub.add_argument("--reset", action="store_true", help="Clear current and completed reading progress")
    sub = command("export", "Export processed volumes to TXT or EPUB")
    sub.add_argument("--format", choices=("txt", "epub"), required=True)
    sub.add_argument("--volume")
    command("validate", "Check the novel workspace and report issues")
    sub = command("analysis-guide", "Print shared analysis instructions for Codex", False)
    sub.add_argument("--workflow", required=True, choices=WORKFLOWS)
    sub = command("save-knowledge", "Save a local Markdown analysis with checked citations", spoilers=True)
    sub.add_argument("--category", choices=manager.CATEGORIES, required=True)
    sub.add_argument("--name", required=True)
    sub.add_argument("--file", type=Path, required=True)
    sub.add_argument("--replace", action="store_true", help="Explicitly replace an existing record")
    sub = command("llm", "Inspect and test Gemini configuration", False)
    modes = sub.add_subparsers(dest="llm_mode", required=True)
    modes.add_parser("status", help="Check local configuration without networking")
    for name in ("models", "test"):
        mode = modes.add_parser(name, help=f"Authorise and run Gemini {name}")
        mode.add_argument("--allow-network", action="store_true", help="Authorise the Gemini API request")
    for name in ("chat", "ask"):
        sub = command(name, "Start interactive Gemini chat" if name == "chat" else "Ask Gemini one question",
                      spoilers=name == "ask")
        sub.add_argument("--allow-cloud", action="store_true", help="Authorise sending novel passages to Gemini")
        sub.add_argument("--enable-download-tools", action="store_true",
                         help="Confirm source policy permits this use and expose per-call confirmed download tools")
        if name == "ask":
            sub.add_argument("--question", required=True)
            sub.add_argument("--workflow", choices=WORKFLOWS)
        else:
            sub.add_argument("--conversation", help="Resume or name a local conversation using a safe ID")
    sub = command("download", "Manage optional Wenku8 downloads")
    modes = sub.add_subparsers(dest="download_mode", required=True)
    modes.add_parser("status", help="Read persistent download progress offline")
    for name in ("preview", "fetch", "resume"):
        mode = modes.add_parser(name, help=f"{name.title()} a permitted Wenku8 download")
        if name != "resume":
            mode.add_argument("--source", required=True, help="Wenku8 novel ID or catalogue URL")
        if name == "fetch":
            mode.add_argument("--volumes", nargs="+", required=True, help="Catalogue volume IDs from preview")
        mode.add_argument("--allow-network", action="store_true", help="Authorise requests to Wenku8")
        mode.add_argument("--confirm-source-policy", action="store_true",
                          help="Confirm that the applicable site terms permit this use")
        mode.add_argument("--refresh", action="store_true", help="Refresh cached responses")
    return cli


def refresh(root, cfg):
    result = processor.process(root, cfg["processing"])
    if cfg["processing"]["generateSearchIndex"]:
        result["index"] = indexer.update(root)
    for format in ("txt", "epub"):
        option = "generateVolumeTxt" if format == "txt" else "generateEpub"
        if result["chapters"] and cfg["processing"][option]:
            result[format] = export(root, cfg, format)
    return result


def llm(args, cfg):
    from .llm import factory
    from .llm.models import Message
    from .llm.usage import Usage
    settings = cfg["llm"]
    if args.llm_mode == "status":
        return {"enabled": settings["enabled"], "provider": settings["provider"],
                "model": settings["model"], "keyConfigured": bool(factory.key()),
                "cloudContentAllowed": settings["allowCloudContent"]}
    if not args.allow_network:
        raise PermissionError("Authorise the API call with --allow-network")
    provider = factory.create(settings, require_model=args.llm_mode == "test")
    if args.llm_mode == "models":
        return {"models": provider.models()}
    usage = Usage(settings)
    reply = usage.generate(provider, [Message("user", "Reply with OK.")], "", [], 32)
    return {"answer": reply.message.text, "usage": usage.status()}


def manage(args, cfg):
    cmd = args.command
    if cmd == "init":
        importer.library().mkdir(exist_ok=True)
        inside(config.ROOT, "logs").mkdir(exist_ok=True)
        with sqlite3.connect(":memory:") as conn:
            return {"workspace": str(config.ROOT), "sqlite": sqlite3.sqlite_version,
                    "fts5Trigram": trigram(conn)}
    if cmd == "list":
        return importer.list_novels()
    if cmd == "add":
        return importer.add(args.novel or input("Novel ID: ").strip(), args.title, args.author,
                            args.language, args.original_language)
    if cmd == "llm":
        return llm(args, cfg)
    if cmd == "analysis-guide":
        lang, analysis = cfg["language"], cfg["analysis"]
        return instructions(lang["preferred"], args.workflow, lang["fallback"],
                            analysis["labelSpeculation"], analysis["allowSpeculation"])
    root = importer.novel_root(args.novel)
    if cmd == "status":
        r = Retrieval(root, cfg, args.allow_spoilers)
        book = r.book
        state = read_json(inside(root, "processing-state.json"))
        return {"id": book["id"], "title": book["title"], "progress": r.progress,
                "volumes": [{"id": v["id"], "order": v["readingOrder"], "status": v["status"],
                             "title": v["title"] if args.allow_spoilers or any(c["id"] in r.allowed for c in v["chapters"]) else None,
                             "chapters": [{"id": c["id"], "order": c["readingOrder"],
                                           "paragraphs": c["paragraphCount"],
                                           "title": c["title"] if c["id"] in r.allowed else None}
                                          for c in v["chapters"]]} for v in book["volumes"]],
                "sourceFailures": len(state["failures"]),
                "indexCurrent": inside(root, "index/search.db").is_file()
                and state["index"] == indexer.signature(book)}
    if cmd == "import":
        if args.source:
            importer.import_source(root, args.source, args.volume, args.volume_title,
                                   args.volume_order, args.single_chapter, args.chapter_order)
        return refresh(root, cfg)
    if cmd == "process":
        return refresh(root, cfg)
    if cmd == "index":
        return indexer.update(root, rebuild=args.rebuild)
    if cmd == "search":
        return Retrieval(root, cfg, args.allow_spoilers).search(
            args.query, args.volume, args.chapter, args.limit, args.from_volume, args.through_volume)
    if cmd == "read":
        return Retrieval(root, cfg, args.allow_spoilers).read_chapter(args.chapter, args.start, args.end)
    if cmd == "progress":
        changes = {"currentVolume": args.volume, "currentChapterId": args.chapter, "currentParagraph": args.paragraph,
                   "completedVolumes": args.completed, "spoilerProtection": args.protect}
        changes = {k: v for k, v in changes.items() if v is not None}
        if args.reset:
            changes.update(currentVolume=None, currentChapterId=None, currentParagraph=None, completedVolumes=[])
        return progress.update(root, changes) if changes else progress.read(root)
    if cmd == "export":
        return {"files": export(root, cfg, args.format, args.volume)}
    if cmd == "validate":
        issues = validator.validate(root, cfg)
        return {"valid": not issues, "issues": issues}
    if cmd == "save-knowledge":
        r = Retrieval(root, cfg, args.allow_spoilers)
        text = args.file.read_text(encoding="utf-8-sig")
        rows = []
        for match in PATTERN.finditer(text):
            novel, volume, chapter, n = match.groups()
            rows.extend(p for p in r.read_chapter(chapter, int(n), int(n), volume) if p["citation"] == match.group())
        return manager.save(root, args.category, args.name, text, rows, r, args.replace)
    if cmd == "download":
        from .providers import wenku8
        mode = args.download_mode
        if mode == "status":
            return wenku8.status(root)
        return wenku8.run(root, cfg, source=getattr(args, "source", None),
                          selection=getattr(args, "volumes", ()), preview=mode == "preview",
                          resume=mode == "resume", network=args.allow_network,
                          policy=args.confirm_source_policy, refresh=args.refresh)
    if cmd in {"chat", "ask"}:
        from .agent.agent import Agent
        from .agent.chat import confirm, run
        from .llm.factory import create
        if not args.allow_cloud or not cfg["llm"]["allowCloudContent"]:
            raise PermissionError("Set llm.allowCloudContent and pass --allow-cloud to authorise cloud content")
        agent = Agent(root, cfg, create(cfg["llm"]), args.allow_cloud, confirm,
                      getattr(args, "conversation", None), args.enable_download_tools)
        if cmd == "chat":
            return run(agent)
        return agent.ask(args.question, args.workflow, args.allow_spoilers)
    raise ValueError("Unsupported command")


def main(argv=None):
    try:
        args = parser().parse_args(argv)
        result = manage(args, config.load(args.config))
        if result is not None:
            print(result if isinstance(result, str) else json.dumps(result, ensure_ascii=False, indent=2))
        if isinstance(result, dict) and (result.get("valid") is False or result.get("complete") is False or result.get("failures")):
            return 1
        return 0
    except (ValueError, OSError, sqlite3.Error, EOFError, KeyError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    raise SystemExit(main())
