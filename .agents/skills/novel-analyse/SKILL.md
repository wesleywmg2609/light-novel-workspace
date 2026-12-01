---
name: novel-analyse
description: Explain novel passages and analyse characters, dialogue, relationships, timelines or summaries.
---

Run `python -m scripts.cli analysis-guide --workflow <workflow>` for the applicable prompt and headings. Build evidence with `search` and `read` in bounded batches across the permitted reading range. Label uncertainty.

In chat, show each source as a clickable Markdown link labeled with the volume, chapter title, and physical TXT line. Use the retrieved `volumeTitle`, `chapterTitle`, `sourcePath`, and `sourceLine`. Resolve `sourcePath` under `novels/<novelId>/` to an absolute local path, then append `:<sourceLine>`. Localize the label and include the volume only once.

`[第 3 卷・〈8 月 28 日（星期五）〉・TXT 第 208 行](E:/workspace/novels/example/processed/volume-3/example-chapter.txt:208)`

Place links with the claims they support. For tables, put the links in a list below the table labeled by row. Use paragraph identifiers for evidence lookup and validation.

On request, save the cited Markdown with `save-knowledge --novel <id> --category <category> --name <name> --file <path>`. In saved Markdown, retain the exact verified paragraph identifiers in HTML comments beside their links so the CLI can check the evidence.
