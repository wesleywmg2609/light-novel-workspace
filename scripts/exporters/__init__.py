from . import epub_exporter, txt_exporter
from ..processor import metadata
from ..utils.locking import lock
from ..utils.paths import atomic, inside


def export(root, config, format, volume=None, allowed=None, snapshot=None):
    if format not in {"txt", "epub"}:
        raise ValueError("Export format must be txt or epub")
    with lock(inside(root, ".workspace.lock")):
        book = metadata(root)
        if snapshot is not None and book["volumes"] != snapshot:
            raise ValueError("Novel content changed. Refresh the reading range before exporting")
        volumes = [v for v in book["volumes"] if volume is None or v["id"] == volume]
        if not volumes:
            raise ValueError("No processed volumes match this export")
        files = []
        for entry in volumes:
            chapters = [c for c in entry["chapters"] if allowed is None
                        or c["id"] in allowed and allowed[c["id"]] == c["paragraphCount"]]
            if not chapters:
                continue
            suffix = "-reading-range" if allowed is not None else ""
            target = inside(root, "exports", format, f"volume-{entry['id']}{suffix}.{format}")
            if format == "txt":
                data = txt_exporter.render(root, entry, chapters)
            else:
                data = epub_exporter.render(root, book, entry, chapters,
                                            config["processing"]["includeIllustrations"])
            atomic(target, data)
            files.append(target.relative_to(root).as_posix())
        return files
