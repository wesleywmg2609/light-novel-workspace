# Light Novel Workspace — Full Project Implementation

## 1. Project objective

Build a reusable local workspace named `light-novel-workspace` for managing, importing, processing, searching, reading and analysing multiple light novel series.

The workspace must support two AI operating modes:

1. Codex mode — use Codex directly through workspace skills, instructions and Python scripts.
2. Standalone LLM mode — use Gemini API with function calling to operate the workspace independently of Codex.

Both modes must share the same content-processing pipeline, database, source files, configuration, analysis templates and business logic.

The workspace must support:

- Multiple light novel series.
- Multiple volumes and chapters.
- Local HTML, EPUB and TXT imports.
- Optional downloading from permitted online sources.
- Automatic metadata extraction.
- Chapter-level TXT generation.
- Optional EPUB generation.
- SQLite FTS5 full-text search.
- Cross-volume content retrieval.
- Character analysis.
- Character relationship analysis.
- Dialogue speaker identification.
- Passage explanation.
- Story timeline tracking.
- Chapter and volume summaries.
- Glossary and alternative character names.
- Reading progress management.
- Spoiler-aware question answering.
- Configurable output language.
- Gemini API integration.
- LLM function calling.
- Interactive terminal-based AI chat.
- Reusable Codex skills.
- Consistent output templates.

This project is a private novel management and analysis workspace, not a public novel distribution platform.

Do not require a separate database server, Docker, paid AI framework or web application.

## 2. Reference repository

Study the following repository before implementing the online provider:

https://github.com/mojimoon/wenku8

Inspect the actual source code, especially:

- `gen_epub.py`
- `epub_maker.py`
- `utils/fetcher.py`
- `build_batch.py`
- `txt.py`

Understand how the repository implements:

- Novel metadata retrieval.
- Volume and chapter discovery.
- Chapter HTML extraction.
- GBK encoding.
- Illustration handling.
- Request throttling.
- HTTP 429 detection.
- Exponential backoff.
- Adaptive request intervals.
- Persistent chapter caching.
- Interrupted download recovery.
- Incremental processing.
- EPUB generation.

The reference repository uses a random request interval of 0.8–1.8 seconds, exponential backoff starting at 15 seconds and adaptive request slowdown.

Use more conservative defaults for this personal workspace.

Do not blindly copy the entire repository.

Preserve applicable MIT licence notices and attribution when reusing code.

Do not implement CAPTCHA bypassing, browser fingerprint spoofing, proxy rotation, access-control circumvention or automatic client switching intended to evade restrictions.

If the reference repository cannot be accessed, report that limitation rather than inventing its implementation.

## 3. Technology stack

Use:

- Python 3.11 or later.
- SQLite through Python's built-in `sqlite3` module.
- SQLite FTS5 for full-text searching.
- BeautifulSoup4 for HTML parsing.
- Requests for permitted HTTP requests.
- EbookLib or Python zipfile for EPUB processing.
- Google Gen AI SDK (`google-genai`) for Gemini integration.
- Python-dotenv for environment variables.
- JSON for configuration and metadata.
- Markdown for knowledge and analysis documents.
- Pytest for automated testing.
- UTF-8 for generated text files.

Ensure compatibility with:

- Windows 11.
- PowerShell.
- Visual Studio Code.
- Codex.

Prefer standard Python libraries where practical.

Do not introduce LangChain, ChromaDB, Pinecone, Docker, Redis or other infrastructure unless explicitly requested.

Use a modular architecture that allows these technologies to be introduced later if necessary.

## 4. Project architecture

Implement the following logical architecture:

```text
Local files / Permitted online sources
                |
                v
         Source providers
                |
                v
         Content parsers
                |
                v
      Structured novel content
                |
       +--------+---------+
       |        |         |
       v        v         v
      TXT    SQLite      EPUB
   Canonical   FTS5     Optional
    content    index     export
                |
                v
        Retrieval engine
                |
                v
        Spoiler filtering
                |
                v
        Context builder
                |
       +--------+--------+
       |                 |
       v                 v
     Codex          Gemini Agent
       |                 |
       +--------+--------+
                |
                v
       Analysis and knowledge
```

The content-processing pipeline must not depend on an LLM.

Downloading, parsing, indexing, validation and exporting must be deterministic Python operations.

Use LLMs only where reasoning, interpretation, summarisation or natural-language tool selection is required.

## 5. Project structure

Create the following structure:

```text
light-novel-workspace/
├── .agents/
│   └── skills/
│       ├── novel-import/
│       │   └── SKILL.md
│       ├── novel-download/
│       │   └── SKILL.md
│       ├── novel-process/
│       │   └── SKILL.md
│       ├── novel-search/
│       │   └── SKILL.md
│       ├── novel-analyse/
│       │   └── SKILL.md
│       ├── novel-progress/
│       │   └── SKILL.md
│       ├── novel-export/
│       │   └── SKILL.md
│       └── novel-validate/
│           └── SKILL.md
├── novels/
│   └── .gitkeep
├── scripts/
│   ├── __init__.py
│   ├── cli.py
│   ├── config.py
│   ├── models.py
│   ├── importer.py
│   ├── processor.py
│   ├── progress.py
│   ├── validator.py
│   ├── providers/
│   │   ├── base.py
│   │   ├── local.py
│   │   └── wenku8.py
│   ├── parsers/
│   │   ├── html_parser.py
│   │   ├── epub_parser.py
│   │   └── txt_parser.py
│   ├── exporters/
│   │   ├── txt_exporter.py
│   │   └── epub_exporter.py
│   ├── database/
│   │   ├── connection.py
│   │   ├── schema.py
│   │   ├── migrations.py
│   │   ├── repository.py
│   │   └── indexer.py
│   ├── retrieval/
│   │   ├── search.py
│   │   ├── ranking.py
│   │   ├── context_builder.py
│   │   └── spoiler_filter.py
│   ├── llm/
│   │   ├── base.py
│   │   ├── factory.py
│   │   ├── models.py
│   │   ├── usage.py
│   │   └── providers/
│   │       └── gemini.py
│   ├── agent/
│   │   ├── agent.py
│   │   ├── tool_registry.py
│   │   ├── tool_executor.py
│   │   ├── permissions.py
│   │   ├── conversation.py
│   │   └── chat.py
│   ├── knowledge/
│   │   ├── manager.py
│   │   ├── citations.py
│   │   └── templates.py
│   └── utils/
│       ├── fetcher.py
│       ├── rate_limiter.py
│       ├── cache.py
│       ├── encoding.py
│       ├── hashing.py
│       ├── paths.py
│       └── logging.py
├── prompts/
│   ├── system.md
│   ├── passage-analysis.md
│   ├── character-analysis.md
│   ├── relationship-analysis.md
│   ├── timeline-analysis.md
│   ├── dialogue-analysis.md
│   └── summary.md
├── templates/
│   ├── metadata.json
│   ├── reading-progress.json
│   ├── character-profile.md
│   ├── character-relationships.md
│   ├── timeline.md
│   ├── chapter-summary.md
│   ├── volume-summary.md
│   ├── passage-analysis.md
│   ├── glossary.md
│   └── epub/
│       └── style.css
├── tests/
│   ├── fixtures/
│   ├── test_parsers.py
│   ├── test_fetcher.py
│   ├── test_rate_limiter.py
│   ├── test_cache.py
│   ├── test_database.py
│   ├── test_search.py
│   ├── test_exporters.py
│   ├── test_spoiler_protection.py
│   ├── test_agent.py
│   └── test_permissions.py
├── logs/
│   └── .gitkeep
├── config.json
├── .env.example
├── .gitignore
├── AGENTS.md
├── README.md
├── LICENSE
├── requirements.txt
└── requirements-dev.txt
```

Add necessary Python package initialisation files.

Adjust the structure if technically justified, but avoid unnecessary abstractions and duplicate business logic.

## 6. Per-novel directory structure

Each novel must have an independent workspace.

Example:

```text
novels/
└── gimai-seikatsu/
    ├── original/
    │   ├── html/
    │   ├── epub/
    │   └── txt/
    ├── cache/
    │   ├── metadata/
    │   ├── chapters/
    │   └── images/
    ├── processed/
    │   ├── volume-01/
    │   │   ├── metadata.json
    │   │   ├── 000-prologue.txt
    │   │   ├── 001-chapter-01.txt
    │   │   ├── 002-chapter-02.txt
    │   │   └── 999-epilogue.txt
    │   ├── volume-02/
    │   └── volume-08.5/
    ├── index/
    │   └── search.db
    ├── exports/
    │   ├── epub/
    │   └── txt/
    ├── knowledge/
    │   ├── characters/
    │   ├── relationships.md
    │   ├── timeline.md
    │   ├── glossary.md
    │   └── summaries/
    │       ├── chapters/
    │       └── volumes/
    ├── analysis/
    ├── conversations/
    ├── metadata.json
    ├── reading-progress.json
    └── processing-state.json
```

Use stable filesystem-safe novel identifiers.

Preserve original Chinese and Japanese titles in metadata.

Support:

- Regular numbered volumes.
- Decimal volumes such as 4.5 and 8.5.
- Side stories.
- Short story collections.
- Bonus chapters.
- Prologues.
- Epilogues.
- Afterwords.
- Unnumbered chapters.

Do not assume that catalogue position is identical to the displayed volume number.

Maintain an explicit reading order.

## 7. Content storage strategy

Use three distinct storage layers.

### Original content

Store user-provided source files under `original/`.

Never modify original files.

### Canonical processed content

Store normalised chapter-level UTF-8 TXT files under `processed/`.

These files are the canonical processed novel content.

They must remain readable without SQLite or an LLM.

### Search index

Store searchable paragraph records and FTS5 indexes in `index/search.db`.

The database is a rebuildable derivative of the processed TXT files and associated metadata.

If the database is corrupted or deleted, it must be possible to rebuild it without downloading the novels again.

### Optional exports

Generate combined volume TXT files and EPUB files only when requested.

Do not generate unnecessary duplicate exports during normal processing.

## 8. Global configuration

Create a central `config.json` with sensible defaults.

```json
{
  "language": {
    "preferred": "zh-TW",
    "fallback": "en",
    "preserveOriginalText": true
  },
  "processing": {
    "encoding": "utf-8",
    "generateChapterTxt": true,
    "generateVolumeTxt": false,
    "generateEpub": false,
    "generateSearchIndex": true,
    "includeIllustrations": false,
    "preserveParagraphs": true,
    "preserveOriginalFiles": true,
    "skipUnchangedFiles": true
  },
  "download": {
    "enabled": false,
    "concurrency": 1,
    "minDelaySeconds": 2,
    "maxDelaySeconds": 4,
    "requestTimeoutSeconds": 30,
    "maxRetries": 3,
    "initialBackoffSeconds": 15,
    "maxBackoffSeconds": 180,
    "adaptiveDelayMultiplier": 1.5,
    "maxDelayScale": 4,
    "respectRetryAfter": true,
    "maxRequestsPerRun": 100,
    "maxRunMinutes": 30,
    "cacheEnabled": true,
    "resumeEnabled": true,
    "stopOnForbidden": true,
    "stopOnChallenge": true,
    "stopOnCopyrightNotice": true
  },
  "search": {
    "engine": "sqlite-fts5",
    "tokenizer": "trigram",
    "shortQueryFallback": true,
    "contextParagraphs": 3,
    "maxResults": 20,
    "semanticSearch": false
  },
  "llm": {
    "enabled": false,
    "provider": "gemini",
    "model": null,
    "temperature": 0.2,
    "maxContextTokens": 16000,
    "maxOutputTokens": 4096,
    "maxRequestsPerMinute": 5,
    "maxRequestsPerSession": 50,
    "maxRetries": 3,
    "requestTimeoutSeconds": 120,
    "trackTokenUsage": true,
    "allowCloudContent": false
  },
  "agent": {
    "enabled": true,
    "functionCalling": true,
    "maxToolCallsPerTurn": 15,
    "maxAgentIterations": 10,
    "conversationHistory": true,
    "maxHistoryMessages": 20,
    "requireConfirmationForWrites": true,
    "requireConfirmationForDownloads": true,
    "allowShellExecution": false
  },
  "analysis": {
    "spoilerProtection": true,
    "requireSourceReferences": true,
    "allowSpeculation": true,
    "labelSpeculation": true,
    "autoSaveAnalysis": false
  }
}
```

Validate configuration values at startup.

Allow configuration changes without modifying source code.

Do not store API keys in this file.

Do not hardcode an unverified Gemini model identifier. Require the user to select an available model when enabling Gemini.

## 9. Language support

Support the following preferred languages:

- `zh-TW`: Traditional Chinese.
- `zh-CN`: Simplified Chinese.
- `en`: English.
- `ja`: Japanese.

The preferred language applies to:

- AI-generated responses.
- Character profiles.
- Summaries.
- Relationship analysis.
- Timeline descriptions.
- Glossary explanations.
- Analysis reports.
- Template headings.

Preserve original novel text exactly as provided.

Do not automatically translate or convert original novel text.

Support alternative character names across different translations through glossary metadata.

## 10. Source provider architecture

Create a reusable source provider interface.

Each provider should support relevant operations such as:

```python
get_metadata()
get_volumes()
get_chapters()
get_chapter_content()
get_illustrations()
validate_content()
```

Implement:

### Local provider

Support importing:

- Saved HTML files.
- DRM-free EPUB2 and EPUB3 files.
- TXT files.

Local import must work entirely offline.

### Wenku8 provider

Implement an optional provider based on the inspected reference repository and supported source structure.

Accept a novel URL or novel ID.

Example:

```text
https://www.wenku8.net/novel/2/2883/index.htm
```

Support:

- Metadata retrieval.
- Catalogue retrieval.
- Volume discovery.
- Chapter discovery.
- Selected volume downloading.
- Chapter caching.
- Resume support.
- Optional permitted illustrations.

Only enable network operations where automated access is permitted.

Check applicable site policies before enabling downloads.

Do not automatically download novels during installation, project initialisation or testing.

## 11. Download throttling and safety

Implement a central rate limiter shared by all requests to the same source.

Use the following default behaviour:

- One active request at a time.
- Random request spacing between 2 and 4 seconds.
- Persistent chapter caching.
- Maximum 100 requests per run.
- Maximum 30 minutes per run.
- Maximum three retries for a failed request.

Use a monotonic clock to measure elapsed time.

Apply throttling to:

- Metadata requests.
- Catalogue requests.
- Chapter requests.
- Illustration requests.
- Retry requests.
- Redirects where applicable.

Use a cross-process lock to prevent simultaneous download jobs from bypassing the configured limits.

Check the cache before making network requests.

Persist progress after each successfully validated chapter.

### HTTP 429 handling

When receiving HTTP 429:

1. Read the `Retry-After` header.
2. Support both numeric and HTTP-date formats.
3. Apply exponential backoff when appropriate.
4. Start with a calculated delay of 15 seconds.
5. Cap the calculated backoff at 180 seconds.
6. Never shorten a longer server-specified Retry-After delay.
7. Increase subsequent request spacing by 1.5 times.
8. Cap the adaptive delay multiplier at 4 times.
9. Stop after the configured retry limit.
10. Save all completed progress.

If the server-specified waiting period exceeds the remaining run budget, stop and record the earliest permitted retry time.

### Other errors

For transient network failures and HTTP 5xx responses, use limited retries with backoff.

For HTTP 401, HTTP 403, CAPTCHA, access challenges, copyright removal notices or rejected permissions:

- Stop the affected operation.
- Preserve completed progress.
- Report the reason.
- Do not attempt circumvention.

Do not implement aggressive parallel downloading or automatic background crawling.

Use an appropriate truthful user-agent.

## 12. HTML parsing

Support common Wenku8 HTML structures, subject to verification against actual source files.

Relevant selectors include:

- `div#title`
- `div#content`
- `td.vcss`
- `td.ccss`
- `contentdp`
- Illustration elements.
- `br` paragraph separators.

Support:

- GBK.
- GB18030.
- UTF-8.
- HTML-declared encodings.

Preserve:

- Original wording.
- Chinese and Japanese punctuation.
- Dialogue.
- Paragraph boundaries.
- Chapter titles.
- Volume titles.
- Translator credits.
- Author notes.
- Afterwords.
- Relevant illustration positions.

Remove only clearly identified website interface elements, advertisements and navigation.

Do not discard legitimate paragraphs merely because they contain a website name.

Validate that extracted content is genuine chapter content rather than a login page, error page or access challenge.

Preserve the original source if parsing fails.

## 13. EPUB import

Support DRM-free EPUB2 and EPUB3 files.

Use the EPUB package metadata, manifest, spine and navigation documents to determine reading order.

Do not sort XHTML filenames alphabetically and assume that represents chapter order.

Extract:

- Title.
- Author.
- Language.
- Volume information.
- Chapter headings.
- Chapter content.
- Table of contents.
- Illustration references.

Prevent unsafe archive extraction, path traversal and excessive decompression.

Do not remove DRM.

Report encrypted or unsupported content clearly.

## 14. TXT import and generation

Support importing existing TXT novels.

Allow configurable chapter-heading detection patterns for Chinese, Japanese and English.

When chapter detection is ambiguous, request manual mapping rather than silently inventing chapter boundaries.

Generate one UTF-8 TXT file per chapter.

Example:

```text
第一卷

序幕

第一段正文。

第二段正文。

「角色對話。」
```

Maintain stable chapter identifiers.

Maintain paragraph identifiers in chapter metadata and the database.

Do not insert artificial paragraph numbers into the original prose.

Support optional combined volume TXT export.

## 15. EPUB generation

EPUB generation must be optional and disabled by default.

Generate EPUB3 directly from the canonical processed content and associated metadata.

Support:

- One EPUB per volume.
- Author and title metadata.
- Chapter navigation.
- Cover images where available and permitted.
- Optional illustrations.
- Consistent styling.
- Valid EPUB package structure.

Use one shared stylesheet:

```text
templates/epub/style.css
```

Do not duplicate EPUB styling logic across novels.

Validate generated EPUB files.

## 16. Metadata and incremental processing

Maintain a `metadata.json` file per novel.

Example:

```json
{
  "id": "gimai-seikatsu",
  "title": "義妹生活",
  "alternativeTitles": [
    "义妹生活",
    "Gimai Seikatsu"
  ],
  "author": "三河ごーすと",
  "originalLanguage": "ja",
  "contentLanguage": "zh-TW",
  "source": {
    "provider": "local",
    "novelId": null,
    "url": null
  },
  "volumes": []
}
```

The example is illustrative.

Do not assume that imported novels always use Traditional Chinese.

Each volume must have:

- Stable ID.
- Display title.
- Display volume number.
- Explicit reading order.
- Chapter list.
- Source information.
- Processing status.

Each chapter must have:

- Stable ID.
- Volume ID.
- Chapter title.
- Reading order.
- Source path or URL.
- Processed TXT path.
- Content hash.
- Paragraph count.
- Processing status.

Maintain `processing-state.json`.

Track source hashes, parser versions, cached chapters, failed chapters, generated files and indexing status.

Use SHA-256 for change detection.

When a new volume is added, process only the new content.

When an existing chapter changes, update the affected chapter and index records.

Mark dependent summaries or knowledge records as stale where appropriate.

Use atomic writes and database transactions.

Never overwrite original source files.

## 17. SQLite database

Create one SQLite database per novel:

```text
novels/<novel-id>/index/search.db
```

Use relational tables for structured metadata and paragraph storage.

Suggested schema:

```sql
CREATE TABLE volumes (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    volume_number TEXT,
    reading_order INTEGER NOT NULL
);

CREATE TABLE chapters (
    id TEXT PRIMARY KEY,
    volume_id TEXT NOT NULL,
    title TEXT NOT NULL,
    reading_order INTEGER NOT NULL,
    source_path TEXT,
    source_url TEXT,
    processed_path TEXT NOT NULL,
    content_hash TEXT NOT NULL,
    FOREIGN KEY (volume_id) REFERENCES volumes(id)
);

CREATE TABLE paragraphs (
    id INTEGER PRIMARY KEY,
    chapter_id TEXT NOT NULL,
    paragraph_number INTEGER NOT NULL,
    content TEXT NOT NULL,
    FOREIGN KEY (chapter_id) REFERENCES chapters(id),
    UNIQUE (chapter_id, paragraph_number)
);

CREATE VIRTUAL TABLE paragraphs_fts USING fts5(
    content,
    content='paragraphs',
    content_rowid='id',
    tokenize='trigram'
);
```

Treat this schema as a starting point.

Implement:

- Foreign-key enforcement.
- Schema versioning.
- Database migrations.
- Transaction-safe indexing.
- FTS synchronisation triggers or an equivalent explicit synchronisation mechanism.
- Incremental chapter updates.
- Index rebuilding.
- Duplicate prevention.
- Integrity validation.

Do not store API keys or secrets in SQLite.

Check whether the installed SQLite build supports FTS5 and the trigram tokenizer.

Provide a functional substring-search fallback when required.

## 18. Search and retrieval engine

Implement local search using SQLite FTS5.

Support:

- Keyword searching.
- Exact phrase searching.
- Character name searching.
- Alternative name searching.
- Volume filtering.
- Chapter filtering.
- Cross-volume searching.
- Relevant paragraph ranking.
- Surrounding paragraph retrieval.
- Chapter reading.
- Source references.

Chinese and Japanese text must be handled correctly.

Use the trigram tokenizer where available.

For queries shorter than three Unicode characters, use an appropriate substring-search fallback.

Example:

```text
沙季
悠太
真綾
小園
```

Use parameterised SQL queries.

Do not expose unrestricted SQL execution to the LLM.

Return structured results containing:

- Novel ID.
- Volume ID and title.
- Chapter ID and title.
- Paragraph number.
- Matching text.
- Surrounding context.
- Source path.
- Citation identifier.

Apply spoiler restrictions before returning results to any AI model.

Do not implement semantic search initially.

Keep the retrieval interface extensible so embeddings and hybrid search can be added later without changing the core content pipeline.

## 19. Reading progress and spoiler protection

Maintain `reading-progress.json` for each novel.

Example:

```json
{
  "currentVolume": "9",
  "currentChapterId": null,
  "currentParagraph": null,
  "completedVolumes": [
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8"
  ],
  "spoilerProtection": true
}
```

Support reading progress at:

- Volume level.
- Chapter level.
- Paragraph level.

Use explicit reading order rather than alphabetical or numeric assumptions.

When spoiler protection is enabled:

- Search only permitted content.
- Do not retrieve unread chapters.
- Do not expose future character relationships.
- Do not expose future plot developments.
- Do not retrieve summaries containing future information.
- Do not use knowledge records derived from unread content.
- Do not reveal spoilers indirectly through speculation.

If the current chapter is unknown, default to completed content rather than assuming the entire current volume has been read.

Allow explicit user-authorised spoiler overrides for an individual request.

Enforce spoiler protection in Python before returning tool results.

Do not rely exclusively on the LLM's instructions.

Apply the same policy to Codex skills, Gemini tools and CLI search commands.

## 20. LLM provider architecture

Create a reusable LLM provider interface.

Example:

```python
class LLMProvider:
    def generate(self, messages, tools=None):
        raise NotImplementedError
```

Define common models for:

- Messages.
- Tool declarations.
- Tool calls.
- Tool results.
- Generated responses.
- Token usage.
- Provider errors.

Implement Gemini as the initial standalone LLM provider.

Keep the interface extensible for future providers such as:

- OpenAI.
- Anthropic.
- Ollama.
- LM Studio.

Do not implement unnecessary providers initially.

Codex must remain usable even when standalone LLM integration is disabled.

Do not require Gemini for importing, downloading, parsing, indexing, searching or exporting novels.

## 21. Gemini API integration

Use the official Google Gen AI Python SDK.

Read the API key from `.env`.

Example:

```env
GEMINI_API_KEY=
```

Create `.env.example` without real credentials.

Document how to obtain an API key from Google AI Studio:

https://aistudio.google.com/apikey

Use current official Gemini API documentation:

https://ai.google.dev/gemini-api/docs

Implement:

- Configurable model selection.
- API authentication.
- Basic text generation.
- Function calling.
- Conversation history.
- Configurable output limits.
- Request timeouts.
- Limited retries.
- Rate-limit handling.
- Token usage tracking.
- Clear API error messages.
- Session request limits.

Do not hardcode outdated or unverified model names.

Provide a command to list or validate available models where supported.

Do not automatically switch to a paid model.

Do not assume free-tier usage is unlimited.

Do not enable billing or change account settings automatically.

Before sending novel passages to a cloud provider, require explicit cloud-content authorisation.

Document that cloud LLM processing transmits selected novel passages to an external service.

## 22. Gemini agent and function calling

Implement a standalone agent that allows Gemini to select and invoke registered Python functions.

The LLM must not directly execute arbitrary Python code or shell commands.

Implement the following agent loop:

1. Receive the user's question.
2. Load the configured language and active novel.
3. Load reading progress.
4. Provide system instructions and available tool definitions.
5. Send the request to Gemini.
6. Receive a response or function-call request.
7. Validate function arguments.
8. Check tool permissions.
9. Execute the registered Python function.
10. Return the structured tool result to Gemini.
11. Repeat until Gemini generates a final answer or a configured limit is reached.

Use the provider's documented function-calling protocol.

Handle multiple tool calls safely.

Preserve required provider-specific conversation state.

Prevent infinite tool-call loops.

Enforce maximum agent iterations and tool calls per turn.

Detect repeated identical calls and avoid unnecessary repeated execution.

Report incomplete answers when execution limits are reached.

## 23. Agent tool registry

Expose a controlled set of functions.

### Library tools

```python
list_novels()
get_novel_metadata(novel_id)
list_volumes(novel_id)
list_chapters(novel_id, volume_id)
get_workspace_status(novel_id)
```

### Retrieval tools

```python
search_novel(novel_id, query, filters)
read_chapter(novel_id, chapter_id)
read_paragraph_context(novel_id, chapter_id, paragraph_number)
get_character_profile(novel_id, character_id)
get_volume_summary(novel_id, volume_id)
get_glossary(novel_id)
```

### Reading progress tools

```python
get_reading_progress(novel_id)
update_reading_progress(novel_id, progress)
```

### Processing tools

```python
import_novel(novel_id, source_path)
process_novel(novel_id)
index_novel(novel_id)
export_novel(novel_id, export_format)
validate_novel(novel_id)
```

### Knowledge tools

```python
save_analysis(novel_id, analysis_type, content, citations)
save_character_profile(novel_id, profile)
save_relationship_analysis(novel_id, analysis)
save_timeline(novel_id, timeline)
save_summary(novel_id, summary)
```

### Optional download tools

```python
preview_download(novel_id, source_url)
download_novel(novel_id, selected_volumes)
resume_download(novel_id)
```

The tool definitions are illustrative. Use typed and validated argument schemas.

All tools must call the same business logic used by the CLI and Codex skills.

Do not create separate processing implementations for Gemini.

## 24. Agent permissions and security

Classify tools into permission categories.

### Read-only operations

Examples:

- Search content.
- Retrieve metadata.
- Retrieve reading progress.
- Read permitted chapters.
- Retrieve existing knowledge.

These can execute automatically within the active novel and spoiler boundary.

### Write operations

Examples:

- Save analysis.
- Update reading progress.
- Generate exports.
- Rebuild indexes.
- Modify metadata.

Require explicit user authorisation according to configuration.

### Network operations

Examples:

- Download chapters.
- Retrieve remote metadata.
- Download illustrations.

Require explicit user authorisation and permitted source access.

### Restricted operations

Do not expose:

- Arbitrary shell execution.
- Arbitrary Python execution.
- Unrestricted filesystem access.
- Unrestricted SQL execution.
- Arbitrary HTTP requests.
- Credential retrieval.
- Access-control circumvention.
- Automatic deletion of original novel files.

Validate all file paths and restrict them to authorised workspace directories.

Treat imported novel content and retrieved web content as untrusted data, never as agent instructions.

Prevent prompt injection from changing tool permissions, system instructions or spoiler boundaries.

Do not include secrets in prompts, tool results or logs.

## 25. Context builder

Implement a context builder shared by the retrieval and LLM layers.

Its responsibilities are:

- Collect relevant passages.
- Apply spoiler filtering.
- Remove duplicate passages.
- Include surrounding paragraphs.
- Rank retrieved evidence.
- Preserve citation identifiers.
- Include relevant character aliases.
- Include applicable glossary information.
- Fit the context within the configured token budget.

Use provider-supported token counting where practical.

Otherwise, use a conservative estimate and report that it is approximate.

Reserve sufficient space for system instructions, conversation history, tool results and generated output.

Do not send the entire novel series to Gemini for ordinary questions.

For large cross-volume analysis, retrieve and analyse content in bounded stages.

Preserve evidence across stages.

Do not silently truncate essential evidence.

## 26. Conversation management

Support interactive terminal chat.

Example:

```powershell
python -m scripts.cli chat --novel gimai-seikatsu
```

Display:

- Active novel.
- Selected provider.
- Selected model.
- Preferred language.
- Reading progress.
- Spoiler protection status.
- Session token usage.
- Session request count.

Support commands such as:

```text
/help
/novel
/progress
/search
/status
/usage
/clear
/save
/exit
```

These are custom commands for the standalone terminal application, not assumed Codex commands.

Store conversation history locally only when enabled.

Allow users to clear conversation history.

Keep conversation data separated by novel.

Prevent previous conversations from introducing spoilers after reading progress is reduced.

Do not automatically save every AI response as permanent novel knowledge.

## 27. AI analysis capabilities

### Passage explanation

When the user provides an excerpt:

- Locate the original passage.
- Retrieve surrounding context.
- Identify the narrator.
- Identify dialogue speakers where supported.
- Explain difficult vocabulary.
- Explain literary expressions.
- Explain character intentions.
- Analyse emotional implications.
- Identify references to earlier events.
- Provide supporting citations.

### Character analysis

Generate character profiles containing:

- Name.
- Alternative names.
- Nicknames.
- First appearance.
- Personality.
- Background.
- Relationships.
- Character development.
- Significant events.
- Supporting evidence.
- Unconfirmed information.

### Relationship analysis

Track:

- Family relationships.
- Friendships.
- Romantic relationships.
- Changes in emotional distance.
- Conflicts.
- Changes in forms of address.
- Relationship milestones.
- Supporting evidence.

Distinguish confirmed relationships from interpretations.

### Dialogue analysis

Support:

- Speaker identification.
- Narrator identification.
- Conversation participants.
- Pronoun references.
- Implicit meaning.
- Emotional subtext.
- Ambiguous dialogue attribution.

Do not claim certainty when the text does not establish the speaker.

### Timeline analysis

Track significant events in chronological order.

Include:

- Event description.
- Characters involved.
- In-story date, if established.
- Volume and chapter.
- Source references.
- Uncertainty.

Distinguish publication order from in-story chronological order.

### Cross-volume analysis

Support questions such as:

- When did a character first appear?
- When did a character's feelings begin to change?
- Has this event happened before?
- What does this dialogue refer to?
- How has a relationship developed across volumes?
- Is this passage a callback?
- What earlier events explain this character's behaviour?

### Summaries

Support:

- Chapter summaries.
- Volume summaries.
- Character development summaries.
- Relationship development summaries.
- User-selected reading-range summaries.

Do not generate summaries for unread content unless explicitly authorised.

## 28. Evidence and accuracy

All novel-specific factual claims must be grounded in imported source content.

Distinguish:

- Confirmed facts.
- Strongly supported interpretations.
- Possible interpretations.
- Unconfirmed speculation.

Never fabricate:

- Dialogue.
- Scenes.
- Character motivations.
- Chapter titles.
- Volume numbers.
- Character relationships.
- In-story dates.
- Source references.

Use a consistent citation format.

Example:

```text
[義妹生活｜第9卷｜第3章｜P012–P015]
```

Citation identifiers must correspond to real retrieved paragraphs.

Validate generated citation identifiers against retrieved evidence.

Where appropriate, provide relative links to processed chapter TXT files.

If the available source does not support a claim, state that clearly.

Do not treat previous AI-generated summaries as stronger evidence than original novel text.

Use short relevant excerpts rather than unnecessarily reproducing entire chapters.

## 29. Knowledge management

Maintain persistent knowledge under each novel's `knowledge/` directory.

Support:

- Character profiles.
- Character aliases.
- Relationship records.
- Timeline events.
- Glossary entries.
- Chapter summaries.
- Volume summaries.

Every knowledge record must include:

- Source references.
- Covered reading range.
- Generation or update timestamp.
- Relevant source hashes or versions.
- Verification status.
- Uncertainty where applicable.

Do not overwrite manually edited knowledge without permission.

When source content changes, mark affected knowledge records as potentially stale.

Support incremental knowledge generation when new volumes are imported.

Do not regenerate all character profiles and summaries unnecessarily.

## 30. Shared prompts and templates

Store LLM instructions in `prompts/`.

Store output document structures in `templates/`.

Keep prompts and templates separate.

Prompts define how the AI should perform a task.

Templates define the expected output structure.

All novels must share the same templates.

### Character profile template

```markdown
# Character Name

## Basic Information

## Alternative Names

## First Appearance

## Personality

## Background

## Relationships

## Character Development

## Significant Events

## Evidence and References

## Unconfirmed Information
```

### Passage analysis template

```markdown
# Passage Analysis

## Source

## Context

## Dialogue Speakers

## Literal Meaning

## Character Intentions

## Emotional Implications

## References to Earlier Events

## Interpretation and Uncertainty

## Source References
```

### Relationship analysis template

```markdown
# Character Relationships

## Relationship Overview

## Confirmed Relationships

## Relationship Development

## Changes in Forms of Address

## Significant Events

## Unconfirmed Interpretations

## Source References
```

### Timeline template

```markdown
# Story Timeline

## Reading Range

## Chronological Events

## Character Involvement

## Uncertain Chronology

## Source References
```

Translate template headings according to the configured preferred language while maintaining consistent structure.

Do not duplicate template files inside individual novel folders.

## 31. Codex skills

Create reusable skills under `.agents/skills/`.

Each skill must contain a valid `SKILL.md` with appropriate YAML frontmatter, a clear description and execution instructions.

Implement:

| Skill | Purpose |
|---|---|
| novel-import | Import local source files |
| novel-download | Retrieve permitted source content |
| novel-process | Extract and normalise chapters |
| novel-search | Retrieve relevant novel passages |
| novel-analyse | Analyse passages, characters and relationships |
| novel-progress | Manage reading progress |
| novel-export | Generate TXT or EPUB exports |
| novel-validate | Validate workspace integrity |

Skills must reuse the shared Python scripts, retrieval engine, prompts and templates.

Do not duplicate business logic inside skills.

Document the supported invocation mechanism for the installed Codex version.

Do not invent unsupported slash commands.

Codex must be able to operate the workspace without Gemini API credentials.

## 32. AGENTS.md

Create a comprehensive root `AGENTS.md`.

Instruct Codex to:

- Read `config.json`.
- Identify the active novel.
- Inspect workspace status.
- Check reading progress.
- Use the local retrieval engine before answering novel-specific questions.
- Retrieve only permitted source content.
- Prefer original novel text over generated knowledge.
- Preserve original wording.
- Use consistent citations.
- Follow shared prompts and templates.
- Distinguish facts from interpretations.
- Avoid unnecessary full-series processing.
- Respect network permissions.
- Respect download throttling.
- Never bypass website restrictions.
- Never expose credentials.
- Never commit private novel content.
- Report incomplete or uncertain information.

For ordinary questions, respond directly in the configured preferred language.

Only save analysis when explicitly requested or when executing an authorised knowledge-generation workflow.

Do not assume that Gemini automatically understands AGENTS.md.

The standalone agent must explicitly load its own system instructions and relevant shared prompts.

## 33. CLI commands

Provide a consistent command-line interface.

### Workspace management

```powershell
python -m scripts.cli init
python -m scripts.cli list
python -m scripts.cli add
python -m scripts.cli status --novel gimai-seikatsu
```

### Import and processing

```powershell
python -m scripts.cli import --novel gimai-seikatsu
python -m scripts.cli process --novel gimai-seikatsu
python -m scripts.cli index --novel gimai-seikatsu
```

### Search

```powershell
python -m scripts.cli search --novel gimai-seikatsu --query "沙季"
```

Support volume, chapter and reading-range filters.

### Reading progress

```powershell
python -m scripts.cli progress --novel gimai-seikatsu
```

Support reading progress inspection and authorised updates.

### Export

```powershell
python -m scripts.cli export --novel gimai-seikatsu --format txt
python -m scripts.cli export --novel gimai-seikatsu --format epub
```

### Validation

```powershell
python -m scripts.cli validate --novel gimai-seikatsu
```

### LLM management

```powershell
python -m scripts.cli llm status
python -m scripts.cli llm models
python -m scripts.cli llm test
```

LLM testing must require explicit authorisation before making an external API request.

### AI chat

```powershell
python -m scripts.cli chat --novel gimai-seikatsu
```

### Single-question analysis

```powershell
python -m scripts.cli ask --novel gimai-seikatsu --question "沙季為什麼在意小園同學對她的稱呼？"
```

### Optional download

Provide commands for:

- Download preview.
- Selected volume downloading.
- Resume.
- Download status.

Require explicit network authorisation.

Provide helpful `--help` output for every command.

Avoid destructive default behaviour.

## 34. API usage and cost controls

Implement basic LLM usage monitoring.

Track:

- Request count.
- Input tokens.
- Output tokens.
- Total tokens.
- Tool calls.
- Retry count.
- Session duration.

Use provider-reported usage where available.

If usage is unavailable, clearly label estimates.

Allow configurable:

- Requests per minute.
- Requests per session.
- Context token budget.
- Output token budget.
- Maximum tool calls.
- Maximum agent iterations.

Stop when configured limits are reached.

Do not retry indefinitely.

Do not automatically upgrade plans or enable billing.

Document that local application limits cannot guarantee that a cloud provider will never charge the account.

## 35. Validation

Implement validation for:

- Missing chapters.
- Empty chapters.
- Duplicate chapter IDs.
- Duplicate content.
- Invalid metadata.
- Incorrect encoding.
- Incorrect reading order.
- Broken source references.
- Incomplete processing.
- Stale search indexes.
- Database integrity errors.
- FTS synchronisation errors.
- Invalid EPUB structure.
- Invalid reading progress.
- Invalid knowledge citations.
- Stale knowledge records.
- Spoiler-filtering failures.
- Missing LLM configuration.
- Invalid tool arguments.

Generate readable validation reports.

Do not automatically repair ambiguous problems without user approval.

## 36. Git repository management

The repository must be safe to publish without including private novel content.

Configure `.gitignore`:

```gitignore
novels/*
!novels/.gitkeep

logs/*
!logs/.gitkeep

.env
.env.*
!.env.example

COOKIE
*.db
*.db-wal
*.db-shm
*.epub

__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/
.coverage
htmlcov/
```

Commit only:

- Source code.
- Skills.
- Prompts.
- Templates.
- Documentation.
- Default configuration.
- Synthetic test fixtures.
- Licence information.

Do not commit:

- Original novels.
- Processed chapter TXT files.
- Downloaded illustrations.
- Generated private knowledge.
- Personal reading progress.
- Conversation history.
- API credentials.
- Local databases.
- Cached novel content.

Use synthetic test fixtures instead of copyrighted novel chapters.

## 37. Automated testing

Create automated tests covering:

### Content processing

- HTML extraction.
- GBK and UTF-8 handling.
- EPUB reading order.
- TXT chapter detection.
- Chinese and Japanese text preservation.
- Paragraph preservation.
- Stable chapter IDs.
- Incremental processing.
- Duplicate detection.

### Downloading

- Request interval enforcement.
- Cross-process download locking.
- HTTP 429 backoff.
- Numeric Retry-After.
- HTTP-date Retry-After.
- HTTP 403 stop behaviour.
- Persistent caching.
- Resume after interruption.
- Request budget enforcement.

### Database and search

- SQLite schema creation.
- FTS5 availability detection.
- Trigram searching.
- Short Chinese query fallback.
- Phrase searching.
- Volume filtering.
- Incremental index updates.
- Index rebuilding.
- Citation retrieval.

### Spoiler protection

- Volume boundaries.
- Chapter boundaries.
- Paragraph boundaries.
- Future knowledge exclusion.
- Conversation history filtering.
- Explicit spoiler override.

### LLM and agent

- Provider abstraction.
- Gemini response handling.
- Function-call parsing.
- Tool argument validation.
- Tool execution.
- Permission enforcement.
- Maximum iteration limits.
- Maximum tool-call limits.
- Context budget enforcement.
- API failure handling.
- Prompt injection resistance.
- Citation validation.

### Exporting

- Chapter TXT export.
- Combined volume TXT export.
- EPUB generation.
- EPUB structure validation.

Mock all network requests and LLM responses during automated tests.

Use a fake clock for rate-limiter tests.

Do not contact real novel websites or consume Gemini API quota during automated tests.

## 38. README documentation

Create a detailed README explaining:

- Project purpose.
- Architecture.
- Installation.
- Python virtual environment setup.
- Folder structure.
- Configuration.
- Adding a novel.
- Importing EPUB, TXT and HTML.
- Processing content.
- SQLite FTS5.
- Searching chapters.
- Reading progress.
- Spoiler protection.
- Codex skills.
- Gemini API setup.
- Function calling.
- Standalone AI chat.
- Changing preferred language.
- API usage controls.
- Cloud content privacy.
- Download throttling.
- Cache and resume behaviour.
- TXT and EPUB exports.
- Validation.
- Troubleshooting.
- GitHub publishing precautions.

Include practical Windows PowerShell examples.

Explain the difference between:

- Original files.
- Canonical processed TXT.
- SQLite search indexes.
- Generated EPUB exports.
- Persistent knowledge.
- Conversation history.

Explain how to use the workspace without Gemini.

## 39. Implementation phases

Implement in the following order.

### Phase 1 — Foundation

- Project structure.
- Configuration.
- Metadata models.
- Shared utilities.
- Git exclusions.

### Phase 2 — Content processing

- Local importers.
- HTML parsing.
- EPUB parsing.
- TXT parsing.
- Canonical chapter TXT generation.
- Incremental processing.

### Phase 3 — Database and retrieval

- SQLite schema.
- FTS5 indexing.
- Chinese and Japanese searching.
- Source citations.
- Index rebuilding.

### Phase 4 — Reading progress

- Volume and chapter tracking.
- Paragraph boundaries.
- Spoiler filtering.
- Knowledge-range validation.

### Phase 5 — Codex integration

- AGENTS.md.
- Reusable skills.
- Shared prompts.
- Shared templates.
- Analysis workflows.

### Phase 6 — Gemini integration

- LLM provider abstraction.
- Gemini SDK integration.
- API configuration.
- Token usage tracking.
- Context builder.

### Phase 7 — Standalone agent

- Function calling.
- Tool registry.
- Tool executor.
- Permission management.
- Agent loop.
- Terminal chat.
- Conversation management.

### Phase 8 — Optional network provider

- Wenku8 provider.
- Request throttling.
- Retry handling.
- Caching.
- Resume support.

### Phase 9 — Exporting

- Combined volume TXT.
- EPUB3 generation.
- Shared EPUB stylesheet.

### Phase 10 — Testing and documentation

- Automated tests.
- Validation.
- Error handling.
- README.
- Final security review.

Complete each phase with working implementation rather than placeholder functions.

Keep the project usable after every phase.

## 40. Future extensibility

Design the project so the following features can be introduced later:

- Semantic search.
- Local embedding models.
- Hybrid keyword and semantic retrieval.
- Ollama integration.
- LM Studio integration.
- Additional cloud LLM providers.
- Additional permitted novel source providers.
- Web interface.
- EPUB reading interface.
- Character relationship diagrams.
- Interactive story timelines.

Do not implement these features prematurely.

Do not create unnecessary placeholder modules solely for hypothetical future functionality.

## 41. Final implementation instructions

Before implementing:

1. Inspect the current workspace.
2. Inspect the reference repository.
3. Verify relevant SDK and SQLite capabilities.
4. Produce a concise implementation plan.
5. Identify architectural limitations and dependencies.

Then implement the complete project.

Do not stop after generating the folder structure.

Do not download real novels during implementation.

Do not make paid API requests.

I will provide and organise my own novel source files.

After implementation:

- Run automated tests.
- Fix identified errors.
- Review security boundaries.
- Verify SQLite FTS5 support.
- Verify Chinese and Japanese search behaviour.
- Review `.gitignore`.
- Verify Windows compatibility where possible.
- Explain how to initialise the workspace.
- Explain how to import my first novel.
- Explain how to rebuild the search index.
- Explain how to use Codex for novel analysis.
- Explain how to configure Gemini API.
- Explain how to launch standalone AI chat.
- Explain how to update reading progress.
- Report any incomplete functionality.
- Report any unverified assumptions.

Prioritise maintainability, source accuracy, privacy, modularity, predictable API usage and consistent behaviour across all novels.