# Light Novel Workspace

English · [简体中文](README.zh-cn.md) · [繁體中文](README.zh-tw.md)

A local-first workspace for importing light novels, searching passages within your reading progress, and producing source-cited analysis.

## Contents

- [Getting started](#getting-started)
  - [Quick start with an AI agent](#quick-start-with-an-ai-agent)
  - [Workflow skills](#workflow-skills)
- [Reading and analysis](#reading-and-analysis)
- [Command-line reference](#command-line-reference)
  - [Optional command-line setup](#optional-command-line-setup)
  - [Output language](#output-language)
  - [Independent commands](#independent-commands)
- [Optional services](#optional-services)
- [Project reference](#project-reference)

## Getting started

### Quick start with an AI agent

1. Pick a novel ID such as `example-novel`. Use one folder for each novel and keep the ID lowercase.
2. Open this workspace in Codex and ask it to add `example-novel` and import your source file into volume `1`. Give it the file path, the novel title, and the intended volume order.
3. For files you prefer to organize yourself, ask Codex to create the novel workspace, then place your sources under its `original/` directory by format and volume. Ask Codex to import the arranged files.

   ```text
   novels/
   └── example-novel/
       └── original/
           ├── epub/1/volume-1.epub
           ├── html/1.5/bonus.html
           └── txt/2/volume-2.txt
   ```

4. Tell Codex where you stopped reading. Ask it to find a line or explain a passage from that reading range.

Use the [empty example tree](novels/.example) as a layout reference. The workspace creates metadata, progress, and output directories when you add a novel.

### Workflow skills

The workflow instructions live in [.agents/skills](.agents/skills). Use the skill picker, a dollar-prefixed skill mention, or a plain-language request.

| Skill | Example request | Work |
| --- | --- | --- |
| `$novel-import` | Import volume 1 for example-novel | Copy or scan local originals |
| `$novel-download` | Preview an authorized Wenku8 catalogue | Preview, download, or resume selected volumes |
| `$novel-process` | Refresh example-novel | Produce canonical chapter TXT and refresh the index |
| `$novel-search` | Find mentions of a character | Retrieve passages and paragraph citations |
| `$novel-analyse` | Explain who is speaking in this passage | Analyse passages, characters, relationships, timelines, or summaries |
| `$novel-progress` | Mark volume 1 as finished | Read or update the spoiler boundary |
| `$novel-export` | Export volume 1 as EPUB | Build volume TXT or EPUB files |
| `$novel-validate` | Check example-novel | Report problems with sources, indexes, exports, and knowledge |

## Reading and analysis

A new novel starts with an empty reading range. Mark completed volumes or specify a chapter and the last paragraph you read. A paragraph value of `0` excludes the current chapter, and omitting the paragraph when setting a chapter marks that chapter as read. A current volume with no chapter exposes only completed volumes. If a source changes, reconfirm progress to allow the changed chapter version. Use `--allow-spoilers` on an individual request when you want it to access unread content.

Search accepts phrases and short names such as `沙季` and `約束`. Use volume, chapter, or reading-range filters to narrow results. Citations use `[novel-id|volume-id|chapter-id|P001]`. Use `analysis-guide --workflow passage` to get the shared analysis instructions and headings. Save a cited Markdown draft explicitly with `save-knowledge`. Saved records retain the hashes of the supporting passages so validation can flag stale evidence.

## Command-line reference

### Optional command-line setup

Use Python 3.11 or newer. Run these commands from the workspace root in PowerShell.

```powershell
python -m venv .venv
$Python = ".\.venv\Scripts\python.exe"
& $Python -m pip install -r requirements.txt
& $Python -m scripts.cli init
& $Python -m scripts.cli list
```

`init` reports SQLite FTS5 trigram support. If trigram is unavailable, a new index uses substring search. Rebuild the index after changing SQLite builds.

### Output language

Edit the `language` block in `config.json`.

```json
{
  "preferred": "zh-TW",
  "fallback": "en",
  "preserveOriginalText": true
}
```

- `preferred` selects the language for Codex and Gemini answers and for analysis headings. Use `eng` or `en` for English, `zh-CN` for Simplified Chinese, `zh-TW` for Traditional Chinese, or `ja` for Japanese. Codes are case-insensitive.
- `fallback` tells the AI which language to use if it cannot answer in your preferred language.
- `preserveOriginalText` must be `true`. Parsed passages, quotations, and exports retain the source language and wording.

CLI command names and diagnostic messages are in English.

### Independent commands

```powershell
& $Python -m scripts.cli add --novel example-novel --title "Example Novel"
& $Python -m scripts.cli import --novel example-novel --source "C:\Books\volume-1.epub" --volume 1
& $Python -m scripts.cli status --novel example-novel
& $Python -m scripts.cli progress --novel example-novel --completed 1
& $Python -m scripts.cli search --novel example-novel --query "約束" --volume 1
& $Python -m scripts.cli process --novel example-novel
& $Python -m scripts.cli index --novel example-novel --rebuild
& $Python -m scripts.cli export --novel example-novel --format epub --volume 1
& $Python -m scripts.cli validate --novel example-novel
```

Run `import` without `--source` to scan the arranged `original/` tree. Import one EPUB per volume and one chapter per saved HTML file. Use `--volume-order` and `--chapter-order` to assign explicit order. For an ambiguous TXT source, use `--single-chapter` if it contains just one chapter, split a copy, or adjust `processing.chapterHeadingPattern`. Use `--format txt` for combined volume text. Use `index --rebuild` to restore the SQLite index from canonical chapter files without rereading originals.

## Optional services

**Gemini.** Copy `.env.example` to `.env` and set `GEMINI_API_KEY`. Enable `llm.enabled`, run `llm models --allow-network`, and set `llm.model` to a model available to your account. Test with `llm test --allow-network`. To send selected passages to Gemini, enable `llm.allowCloudContent` and pass `--allow-cloud` on `chat --novel example-novel` or `ask --novel example-novel --question "Who is speaking?"`. Chat supports `/help`, `/search`, `/progress`, and `/status`. Tool results follow the reading boundary, and prior conversations are reused only with the same boundary. Local request limits cannot guarantee zero charges. [Google AI Studio](https://aistudio.google.com/apikey)

**Wenku8.** Confirm that the site allows your use, then enable `download.enabled`. Run `download --novel example-novel preview --source NOVEL_ID --allow-network --confirm-source-policy`. Select catalogue volumes with `fetch --source NOVEL_ID --volumes 1` using the same flags. Use `status` to check the cache and `resume` with the network and policy flags to continue. Run `process` after downloading. The downloader checks site policy, limits requests, respects `Retry-After`, and resumes from validated cache entries.

## Project reference

| Path | Contents |
| --- | --- |
| `novels/.example/` | Empty, tracked layout reference |
| `novels/<id>/original/` | Private source copies |
| `novels/<id>/processed/` | Canonical chapter TXT and manifests |
| `novels/<id>/index/` and `cache/` | Rebuildable search index and download cache |
| `novels/<id>/exports/` | Optional combined TXT and EPUB files |
| `novels/<id>/knowledge/`, `analysis/`, `conversations/` | Private cited records, analysis, and optional Gemini history |
| `scripts/`, `prompts/`, and `templates/` | Shared CLI, AI instructions, and document templates |
| `tests/` | Synthetic fixtures and offline tests |

Git ignores novel data, credentials, and generated files. Only placeholders under `.example` are tracked. Review staged files before publishing and back up private novel folders separately.

Install `requirements-dev.txt` and run `& $Python -m pytest` for verification. Tests use synthetic passages and mocked network responses. Live Gemini and Wenku8 access require separate authorized verification. EPUB import supports DRM-free EPUB2 and EPUB3. For illustrated EPUB exports, enable `processing.includeIllustrations` and keep supported raster images locally alongside their sources.

