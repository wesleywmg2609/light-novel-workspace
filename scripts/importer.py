from pathlib import Path
from .config import ROOT
from .providers.local import EXTENSIONS
from .utils.paths import atomic, identifier, inside, read_json, write_json
from .utils.locking import lock

DIRECTORIES = ("original/html", "original/epub", "original/txt", "cache/metadata",
               "cache/chapters", "cache/images", "processed", "index", "exports/epub",
               "exports/txt", "knowledge/characters", "knowledge/summaries/chapters",
               "knowledge/summaries/volumes", "analysis", "conversations")


def library():
    return inside(ROOT, "novels")


def novel_root(novel_id):
    base = library()
    path = inside(base, identifier(novel_id))
    if path != base / novel_id or not inside(path, "metadata.json").is_file():
        raise ValueError(f"Unknown novel: {novel_id}")
    return path


def add(novel_id, title=None, author="", language="", original_language=""):
    base = library()
    path = inside(base, identifier(novel_id))
    if path != base / novel_id:
        raise ValueError("Novel workspace must be a direct library directory")
    path.mkdir(parents=True, exist_ok=True)
    with lock(inside(path, ".workspace.lock")):
        metadata = inside(path, "metadata.json")
        if metadata.exists():
            raise ValueError(f"Novel already exists: {novel_id}")
        for name in DIRECTORIES:
            inside(path, name).mkdir(parents=True, exist_ok=True)
        value = read_json(ROOT / "templates/metadata.json")
        value.update(id=novel_id, title=title or novel_id, author=author,
                     contentLanguage=language, originalLanguage=original_language, titleExplicit=bool(title))
        write_json(inside(path, "reading-progress.json"), read_json(ROOT / "templates/reading-progress.json"))
        write_json(inside(path, "processing-state.json"), {"sources": {}, "failures": {}, "index": None})
        write_json(metadata, value)
    return value


def list_novels():
    return [path.name for path in sorted(library().iterdir())
            if path.name != ".example" and path.is_dir() and not path.is_symlink() and path.resolve() == path
            and (path / "metadata.json").is_file()]


def import_source(root, source, volume, volume_title=None, order=None, single=False, chapter_order=None):
    source = Path(source)
    suffix = source.suffix.lower()
    if suffix not in EXTENSIONS or not source.is_file():
        raise ValueError("Supply an existing TXT, HTML or DRM-free EPUB file")
    volume = identifier(volume)
    if order is not None and order < 1 or chapter_order is not None and chapter_order < 1:
        raise ValueError("Reading order must be positive")
    category = suffix[1:] if suffix in {".txt", ".epub"} else "html"
    target = inside(root, "original", category, volume, source.name)
    data = source.read_bytes()
    with lock(inside(root, ".workspace.lock")):
        if target.exists() and target.read_bytes() != data:
            raise ValueError("An original with this name already exists. Preserve it and use a different source name")
        if not target.exists():
            atomic(target, data)
        mapping_path = inside(root, "source-map.json")
        mapping = read_json(mapping_path) if mapping_path.exists() else {}
        key = target.relative_to(root).as_posix()
        mapping[key] = {"volume": volume, "volumeTitle": volume_title,
                        "volumeOrder": order, "single": single, "chapterOrder": chapter_order}
        write_json(mapping_path, mapping)
    return key
