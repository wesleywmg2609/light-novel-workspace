from .processor import metadata, chapters
from .utils.locking import lock
from .utils.paths import identifier, inside, read_json, write_json


def read(root):
    return read_json(inside(root, "reading-progress.json"))


def limits(book, progress):
    volumes = {v["id"]: v for v in book["volumes"]}
    completed = progress["completedVolumes"]
    vid, cid, paragraph = (progress[k] for k in ("currentVolume", "currentChapterId", "currentParagraph"))
    if type(progress["spoilerProtection"]) is not bool or not isinstance(completed, list):
        raise ValueError("Invalid reading progress")
    completed_ids = {identifier(v) for v in completed}
    if len(completed_ids) != len(completed):
        raise ValueError("Invalid volume in reading progress")
    if vid is not None:
        identifier(vid)
    allowed = {c["id"]: c["paragraphCount"] for v, c in chapters(book) if v["id"] in completed_ids}
    if vid is None or cid is None:
        if cid is not None or paragraph is not None:
            raise ValueError("A paragraph requires an active volume and chapter")
        return allowed
    if vid not in volumes:
        raise ValueError("Import the current volume before setting chapter progress")
    chapter = next((c for c in volumes[vid]["chapters"] if c["id"] == cid), None)
    if chapter is None:
        raise ValueError("The chapter does not belong to the current volume")
    if paragraph is not None and (type(paragraph) is not int or not 0 <= paragraph <= chapter["paragraphCount"]):
        raise ValueError("Invalid reading paragraph")
    boundary = (volumes[vid]["readingOrder"], chapter["readingOrder"])
    for v, c in chapters(book):
        location = (v["readingOrder"], c["readingOrder"])
        if location < boundary:
            allowed[c["id"]] = c["paragraphCount"]
        elif location == boundary:
            allowed[c["id"]] = min(allowed.get(c["id"], c["paragraphCount"]),
                                    c["paragraphCount"] if paragraph is None else paragraph)
    return allowed


def update(root, changes):
    keys = {"currentVolume", "currentChapterId", "currentParagraph", "completedVolumes", "spoilerProtection"}
    if not changes or not changes.keys() <= keys:
        raise ValueError("Invalid reading-progress fields")
    with lock(inside(root, ".workspace.lock")):
        value = read(root)
        if "currentVolume" in changes and "currentChapterId" not in changes:
            value.update(currentChapterId=None, currentParagraph=None)
        if "currentChapterId" in changes and "currentParagraph" not in changes:
            value["currentParagraph"] = None
        value.update(changes)
        book = metadata(root)
        allowed = limits(book, value)
        value["readSources"] = {c["id"]: c["contentHash"] for _, c in chapters(book) if c["id"] in allowed}
        write_json(inside(root, "reading-progress.json"), value)
    return value
