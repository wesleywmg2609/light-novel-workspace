from typing import Protocol
from .models import Message, Response


class LLMProvider(Protocol):
    def generate(self, messages: list[Message], system: str, tools: list[dict]) -> Response: ...
