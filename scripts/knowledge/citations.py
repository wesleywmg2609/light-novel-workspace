import re

PATTERN = re.compile(r"\[([^\[\]\n]+)\|([a-z0-9.-]+)\|([a-f0-9]{20})\|P([0-9]{3,})\]")
CITATION_LIKE = re.compile(r"\[[^\[\]\n]*\|P[^\[\]\n]*\]")


def citation(novel, volume, chapter, number):
    return f"[{novel}|{volume}|{chapter}|P{number:03d}]"


def references(text):
    return {match.group() for match in PATTERN.finditer(text)}


def validate(answer, evidence, required=True):
    matching = references(answer)
    if set(CITATION_LIKE.findall(answer)) - matching or matching - set(evidence):
        raise ValueError("Answer used a citation outside the retrieved evidence")
    if evidence and required and not matching:
        raise ValueError("Answer supplied no verified citation")
