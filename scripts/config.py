from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[1]
LANGUAGE_CODES = {"zh-tw": "zh-TW", "zh-cn": "zh-CN", "en": "en", "eng": "en", "ja": "ja"}
NUMERIC = {
    "temperature": (0, 2), "maxRetries": (0, 10), "contextParagraphs": (0, 20),
    "minDelaySeconds": (2, 3600), "maxDelaySeconds": (2, 3600),
    "adaptiveDelayMultiplier": (1, 10), "maxDelayScale": (1, 20),
}
FIXED = {
    "processing": {"encoding": "utf-8", "generateChapterTxt": True,
                   "preserveOriginalFiles": True, "preserveParagraphs": True},
    "search": {"engine": "sqlite-fts5", "tokenizer": "trigram", "semanticSearch": False},
    "download": {"concurrency": 1, "stopOnForbidden": True,
                 "stopOnChallenge": True, "stopOnCopyrightNotice": True,
                 "respectRetryAfter": True},
    "agent": {"allowShellExecution": False, "requireConfirmationForDownloads": True},
    "analysis": {"autoSaveAnalysis": False},
    "language": {"preserveOriginalText": True},
}


def normalize_language(value):
    key = value.strip().lower() if isinstance(value, str) else ""
    if key not in LANGUAGE_CODES:
        raise ValueError("Unsupported output language. Use eng, en, zh-CN, zh-TW, or ja")
    return LANGUAGE_CODES[key]


def load(path=None):
    cfg = json.loads(Path(path or ROOT / "config.json").read_text(encoding="utf-8"))
    defaults = json.loads((ROOT / "templates/config-defaults.json").read_text(encoding="utf-8"))
    if not isinstance(cfg, dict) or set(cfg) != set(defaults):
        raise ValueError("Configuration sections must match the defaults")
    for section, fields in defaults.items():
        values = cfg[section]
        if not isinstance(values, dict) or set(values) != set(fields):
            raise ValueError(f"Invalid configuration keys in {section}")
        for key, default in fields.items():
            value = values[key]
            if key == "model":
                valid = value is None or isinstance(value, str) and bool(value.strip())
            elif key == "chapterHeadingPattern":
                valid = isinstance(value, str) and bool(value)
                if valid:
                    re.compile(value)
            elif isinstance(default, (int, float)) and type(default) is not bool:
                low, high = NUMERIC.get(key, (1, 1_000_000))
                valid = type(value) in ({int} if key.startswith(("maxRequests", "maxContext", "maxOutput", "maxHistory", "maxTool", "maxAgent", "maxResults")) or key in {"concurrency", "maxRetries", "contextParagraphs"} else {int, float}) and low <= value <= high
            else:
                valid = type(value) is type(default)
            if not valid:
                raise ValueError(f"Invalid configuration value for {section}.{key}")
    if any(cfg[s][k] != v for s, fields in FIXED.items() for k, v in fields.items()):
        raise ValueError("Configuration changes a required workspace invariant")
    language = cfg["language"]
    language["preferred"] = normalize_language(language["preferred"])
    language["fallback"] = normalize_language(language["fallback"])
    dl = cfg["download"]
    if dl["maxDelaySeconds"] < dl["minDelaySeconds"] or dl["maxBackoffSeconds"] < dl["initialBackoffSeconds"]:
        raise ValueError("Download delay bounds are reversed")
    if cfg["llm"]["provider"] != "gemini" or cfg["llm"]["maxContextTokens"] <= cfg["llm"]["maxOutputTokens"]:
        raise ValueError("Invalid provider or token budget")
    return cfg
