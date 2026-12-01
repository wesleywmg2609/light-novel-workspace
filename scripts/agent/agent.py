import json

from .conversation import Conversation
from .tool_executor import execute
from .tool_registry import registry
from ..knowledge.citations import validate
from ..knowledge.templates import instructions
from ..llm.models import Message
from ..llm.usage import Usage
from ..retrieval.context_builder import bounded, estimate, search_context
from ..retrieval.search import Retrieval
from ..utils.hashing import digest


def boundary(retrieval):
    return digest(json.dumps(
        sorted((cid, n, retrieval.chapters[cid][1]["contentHash"]) for cid, n in retrieval.allowed.items()),
        ensure_ascii=False).encode())


def wire(messages):
    return [{"role": m.role, "text": m.text, "results": [(c.name, c.id, r) for c, r in m.results],
             "provider": m.native.model_dump(mode="json", exclude_none=True) if m.native is not None else None}
            for m in messages]


class Agent:
    def __init__(self, root, config, provider, cloud_authorized=False, confirm=None, conversation=None,
                 download_tools=False):
        if not config["agent"]["enabled"] or not config["llm"]["enabled"]:
            raise ValueError("Enable the agent and LLM in config.json before using cloud chat")
        if not cloud_authorized or not config["llm"]["allowCloudContent"]:
            raise PermissionError("Cloud chat requires allowCloudContent and explicit per-session cloud authorisation")
        self.root, self.config, self.provider = root, config, provider
        self.confirm = confirm or (lambda *_: False)
        self.download_tools = download_tools
        self.usage = Usage(config["llm"])
        self.conversation = Conversation(root, config["agent"], conversation)

    def passages(self, rows):
        return bounded(rows, self.result_budget)

    def search(self, **filters):
        return search_context(self.retrieval, self.result_budget, **filters)

    def ask(self, question, workflow=None, override=False):
        if not question.strip():
            raise ValueError("Enter a nonempty question")
        self.retrieval = Retrieval(self.root, self.config, override)
        initial_boundary = boundary(self.retrieval)
        self.progress_changed = False
        self.evidence = {}
        known = {}
        agent, llm, language, analysis = (self.config[k] for k in ("agent", "llm", "language", "analysis"))
        system = instructions(language["preferred"], workflow, language["fallback"],
                              analysis["labelSpeculation"], analysis["allowSpeculation"])
        tools = {t.name: t for t in registry(self)} if agent["functionCalling"] else {}
        declarations = [t.schema() for t in tools.values()]
        input_limit = llm["maxContextTokens"] - llm["maxOutputTokens"]
        fixed = estimate([system, declarations])
        question_message = Message("user", question)
        history = [] if override else self.conversation.recall(initial_boundary)
        while history and fixed + estimate(wire([*history, question_message])) >= input_limit:
            history = history[2:]
        messages = [*history, question_message]
        total_calls = 0

        def current_boundary():
            return not self.progress_changed and boundary(Retrieval(self.root, self.config, override)) == initial_boundary

        def interrupted():
            return {"complete": False, "answer": "The reading boundary changed. Start a new turn.",
                    "usage": self.usage.status()}

        for _ in range(agent["maxAgentIterations"]):
            if not current_boundary():
                return interrupted()
            size = fixed + estimate(wire(messages))
            if size >= input_limit:
                break
            reply = self.usage.generate(self.provider, messages, system, declarations, size)
            if not current_boundary():
                return interrupted()
            if not reply.calls:
                if not reply.message.text or not self.evidence and analysis["requireSourceReferences"]:
                    return {"complete": False, "answer": "No verified passages were retrieved for this question.", "usage": self.usage.status()}
                validate(reply.message.text, self.evidence, analysis["requireSourceReferences"])
                if not override:
                    self.conversation.record(initial_boundary, question, reply.message.text)
                return {"complete": True, "answer": reply.message.text, "usage": self.usage.status()}
            if total_calls + len(reply.calls) > agent["maxToolCallsPerTurn"]:
                break
            messages.append(reply.message)
            remaining = input_limit - fixed - estimate(wire(messages))
            self.result_budget = max(0, (remaining - 300) // len(reply.calls))
            if not self.result_budget:
                break
            results = []
            for call in reply.calls:
                if not current_boundary():
                    return interrupted()
                key = (call.name, json.dumps(call.arguments, sort_keys=True))
                total_calls += 1
                if key not in known:
                    self.usage.tool_calls += 1
                    known[key] = execute(tools[call.name], call.arguments, self.config, self.confirm) if call.name in tools else {"error": "Unknown tool"}
                result = known[key]
                if estimate(result) > self.result_budget:
                    result = {"error": "Tool result exceeds remaining context. Request a narrower range"}
                results.append((call, result))
            message = Message("user", results=tuple(results))
            if fixed + estimate(wire([*messages, message])) >= input_limit:
                break
            for _, result in results:
                for passage in result.get("passages", []):
                    if self.retrieval.valid_evidence(passage):
                        self.evidence[passage["citation"]] = passage
            messages.append(message)
        return {"complete": False, "answer": "The agent reached its context or execution limit. Try a narrower reading range.",
                "usage": self.usage.status()}
