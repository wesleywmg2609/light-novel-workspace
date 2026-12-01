from ..config import ROOT, normalize_language
from ..utils.paths import read_json

LANGUAGE_NAMES = {"zh-TW": "Traditional Chinese", "zh-CN": "Simplified Chinese",
                  "en": "English", "ja": "Japanese"}
WORKFLOWS = {
    "passage": ("passage-analysis", "passage-analysis"),
    "character": ("character-analysis", "character-profile"),
    "relationship": ("relationship-analysis", "character-relationships"),
    "timeline": ("timeline-analysis", "timeline"),
    "dialogue": ("dialogue-analysis", "passage-analysis"),
    "chapter-summary": ("summary", "chapter-summary"),
    "volume-summary": ("summary", "volume-summary"),
    "glossary": ("character-analysis", "glossary"),
}


def instructions(language, workflow=None, fallback="en", label_speculation=True, allow_speculation=True):
    language = normalize_language(language)
    fallback = normalize_language(fallback)
    system = (ROOT / "prompts/system.md").read_text(encoding="utf-8")
    system += f"\nResponse language: {LANGUAGE_NAMES[language]}. Fallback: {LANGUAGE_NAMES[fallback]}."
    if not allow_speculation:
        system += "\nOmit speculation."
    elif label_speculation:
        system += "\nLabel speculation explicitly."
    if workflow:
        prompt, template = WORKFLOWS[workflow]
        system += "\n" + (ROOT / "prompts" / f"{prompt}.md").read_text(encoding="utf-8")
        text = (ROOT / "templates" / f"{template}.md").read_text(encoding="utf-8")
        if language in {"zh-CN", "zh-TW"}:
            headings = read_json(ROOT / "templates/heading-translations.json")
            lines = []
            for line in text.splitlines():
                marker, _, title = line.partition(" ")
                lines.append(f"{marker} {headings[title][language]}" if marker in {"#", "##"} else line)
            text = "\n".join(lines) + "\n"
        heading_rule = "Translate the headings to Japanese." if language == "ja" else "Use the headings as written."
        system += f"\nUse the following structure. {heading_rule}\n{text}"
    return system
