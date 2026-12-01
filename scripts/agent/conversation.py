from uuid import uuid4
from ..llm.models import Message
from ..utils.locking import lock
from ..utils.paths import identifier, inside, read_json, write_json


class Conversation:
    def __init__(self, root, config, name=None):
        self.path = inside(root, "conversations", identifier(name or uuid4().hex) + ".json")
        self.config = config
        self.history = []

    def load(self, boundary):
        if not self.config["conversationHistory"] or not self.path.exists():
            return
        value = read_json(self.path)
        if value["boundary"] == boundary:
            self.history = [Message(role, text) for role, text in value["messages"]
                            if role in ("user", "model") and isinstance(text, str)]

    def recall(self, boundary):
        if not self.config["conversationHistory"]:
            return []
        self.history = []
        self.load(boundary)
        return self.history[-2 * (self.config["maxHistoryMessages"] // 2):] if self.config["maxHistoryMessages"] >= 2 else []

    def record(self, boundary, question, answer):
        if not self.config["conversationHistory"]:
            return
        limit = 2 * (self.config["maxHistoryMessages"] // 2)
        with lock(self.path.with_suffix(".lock")):
            history = self.recall(boundary)
            messages = [(m.role, m.text) for m in history] + [("user", question), ("model", answer)]
            write_json(self.path, {"boundary": boundary, "messages": messages[-limit:] if limit else []})
