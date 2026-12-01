from ..processor import chapters
from ..progress import limits


def permitted(book, progress, protect=True, override=False):
    if override or not protect or not progress["spoilerProtection"]:
        return {c["id"]: c["paragraphCount"] for _, c in chapters(book)}
    allowed = limits(book, progress)
    hashes = progress.get("readSources", {})
    return {c["id"]: allowed[c["id"]] for _, c in chapters(book)
            if c["id"] in allowed and hashes.get(c["id"]) == c["contentHash"]}
