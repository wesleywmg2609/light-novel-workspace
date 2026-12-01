import json


def confirm(name, args):
    print(json.dumps({"operation": name, "arguments": args}, ensure_ascii=False, indent=2))
    return input("Authorise this operation? [y/N] ").strip().lower() == "y"


def run(agent, override=False):
    from ..retrieval.search import Retrieval
    cfg = agent.config
    seen = Retrieval(agent.root, cfg, override)
    print(json.dumps({"novel": seen.book["title"], "provider": cfg["llm"]["provider"],
                      "model": cfg["llm"]["model"], "language": cfg["language"]["preferred"],
                      "spoilerProtection": not override and cfg["analysis"]["spoilerProtection"]
                      and seen.progress["spoilerProtection"], "progress": {
                          k: v for k, v in seen.progress.items() if k != "readSources"},
                      "usage": agent.usage.status()}, ensure_ascii=False))
    while True:
        try:
            line = input("> ").strip()
            if line in {"/exit", "/quit"}:
                return
            if not line:
                continue
            if line == "/help":
                print("/novel, /progress, /search QUERY, /status, /quit")
                continue
            if line == "/status":
                result = agent.usage.status()
            elif line == "/novel":
                result = seen.book["title"]
            elif line == "/progress":
                from ..progress import read
                result = {k: v for k, v in read(agent.root).items() if k != "readSources"}
            elif line.startswith("/search "):
                result = Retrieval(agent.root, cfg, override).search(line[8:])
            elif line.startswith("/"):
                print("Unknown command. Use /help.")
                continue
            else:
                result = agent.ask(line, override=override)
            print(json.dumps(result, ensure_ascii=False, indent=2))
        except (EOFError, KeyboardInterrupt):
            return
        except (ValueError, OSError) as exc:
            print(str(exc))
