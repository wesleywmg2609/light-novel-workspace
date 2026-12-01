---
name: novel-import
description: Import user-supplied HTML, TXT or EPUB files into a novel workspace.
---

Run `python -m scripts.cli import --novel <id> --source <file> --volume <id>`. Set `--volume-order` and `--chapter-order` when the file order differs from reading order. For ambiguous TXT, have the user confirm a single chapter or supply a manual split. Originals already organized under `original/<format>/<volume>/` can be imported without `--source`.
