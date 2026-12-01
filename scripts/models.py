from dataclasses import dataclass, field


@dataclass
class ParsedChapter:
    key: str
    title: str
    paragraphs: list[str]
    illustrations: list[dict] = field(default_factory=list)


@dataclass
class ParsedBook:
    chapters: list[ParsedChapter]
    title: str = ""
    author: str = ""
    language: str = ""
    navigation: list[dict] = field(default_factory=list)
