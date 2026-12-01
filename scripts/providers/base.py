from typing import Protocol
from pathlib import Path
from ..models import ParsedBook


class LocalSource(Protocol):
    def parse(self, path: Path, data: bytes, title: str, single: bool = False) -> ParsedBook: ...
