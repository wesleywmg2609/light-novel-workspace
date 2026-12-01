from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict
    id: str | None = None


@dataclass(frozen=True)
class Message:
    role: str
    text: str = ""
    native: Any = None
    results: tuple = ()


@dataclass
class Response:
    message: Message
    calls: list[ToolCall] = field(default_factory=list)
    input_tokens: int | None = None
    output_tokens: int | None = None
    total_tokens: int | None = None


class ProviderError(ValueError):
    def __init__(self, message, transient=False):
        super().__init__(message)
        self.transient = transient
