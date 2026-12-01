from collections import deque
import time

from .models import ProviderError
from ..retrieval.context_builder import estimate


class Usage:
    def __init__(self, config, clock=time.monotonic, sleep=time.sleep):
        self.config = config
        self.clock, self.sleep = clock, sleep
        self.started = clock()
        self.recent = deque()
        self.requests = self.retries = self.tool_calls = 0
        self.input_tokens = self.output_tokens = self.total_tokens = 0
        self.estimated = False

    def generate(self, provider, messages, system, tools, input_estimate):
        for retry in range(self.config["maxRetries"] + 1):
            if self.requests >= self.config["maxRequestsPerSession"]:
                raise ProviderError("Session request budget reached")
            while self.recent and self.clock() - self.recent[0] >= 60:
                self.recent.popleft()
            if len(self.recent) >= self.config["maxRequestsPerMinute"]:
                self.sleep(max(0, 60 - (self.clock() - self.recent.popleft())))
            self.recent.append(self.clock())
            self.requests += 1
            self.retries += bool(retry)
            try:
                result = provider.generate(messages, system, tools)
            except ProviderError as exc:
                if not exc.transient or retry == self.config["maxRetries"] or self.requests >= self.config["maxRequestsPerSession"]:
                    raise
                self.sleep(min(30, 2 ** retry))
                continue
            if self.config["trackTokenUsage"]:
                i = result.input_tokens if result.input_tokens is not None else input_estimate
                o = result.output_tokens if result.output_tokens is not None else estimate(result.message.text)
                self.estimated |= None in (result.input_tokens, result.output_tokens, result.total_tokens)
                self.input_tokens += i
                self.output_tokens += o
                self.total_tokens += result.total_tokens if result.total_tokens is not None else i + o
            return result

    def status(self):
        return {"requests": self.requests, "retries": self.retries, "toolCalls": self.tool_calls,
                "seconds": round(self.clock() - self.started, 2),
                "inputTokens": self.input_tokens, "outputTokens": self.output_tokens,
                "totalTokens": self.total_tokens, "includesEstimates": self.estimated,
                "tokenTracking": self.config["trackTokenUsage"]}
