import re
from ..models import ParsedBook, ParsedChapter
from ..utils.encoding import decode


def paragraphs(text):
    return [line for line in text.split("\n") if line.strip()]


def parse(data, title, pattern, single=False):
    lines = decode(data).replace("\r\n", "\n").replace("\r", "\n").split("\n")
    if single:
        return ParsedBook([ParsedChapter("1", title, paragraphs("\n".join(lines)))])
    headings = [i for i, line in enumerate(lines) if re.fullmatch(pattern, line.strip())]
    if not headings or any(line.strip() for line in lines[:headings[0]]):
        raise ValueError("Ambiguous TXT chapter boundaries. Map this file as one chapter or split it manually")
    chapters = []
    occurrences = {}
    for start, end in zip(headings, headings[1:] + [len(lines)]):
        heading = lines[start].strip()
        occurrences[heading] = occurrences.get(heading, 0) + 1
        chapters.append(ParsedChapter(f"{heading}:{occurrences[heading]}", heading,
                                      paragraphs("\n".join(lines[start + 1:end]))))
    return ParsedBook(chapters)
