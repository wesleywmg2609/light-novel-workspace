from google import genai
from google.genai import errors, types
import httpx

from ..models import Message, ProviderError, Response, ToolCall


class Gemini:
    def __init__(self, key, config, client=None):
        self.config = config
        self.client = client or genai.Client(api_key=key, http_options=types.HttpOptions(
            timeout=int(config["requestTimeoutSeconds"] * 1000),
            retry_options=types.HttpRetryOptions(attempts=1)))

    @staticmethod
    def content(message):
        if message.native is not None:
            return message.native
        if message.results:
            parts = [types.Part(function_response=types.FunctionResponse(
                name=call.name, id=call.id, response=result)) for call, result in message.results]
        else:
            parts = [types.Part.from_text(text=message.text)]
        return types.Content(role=message.role, parts=parts)

    def generate(self, messages, system, tools):
        config = types.GenerateContentConfig(
            system_instruction=system, temperature=self.config["temperature"],
            max_output_tokens=self.config["maxOutputTokens"],
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
            tools=[types.Tool(function_declarations=[
                types.FunctionDeclaration(name=t["name"], description=t["description"],
                                          parameters_json_schema=t["parameters"]) for t in tools])] if tools else None,
        )
        try:
            result = self.client.models.generate_content(
                model=self.config["model"], contents=[self.content(m) for m in messages], config=config)
        except errors.APIError as exc:
            code = exc.code
            raise ProviderError(f"Gemini API returned HTTP {code}", code in {429, 500, 502, 503, 504}) from None
        except httpx.TransportError:
            raise ProviderError("Gemini transport error", True) from None
        candidate = result.candidates[0] if result.candidates else None
        if not candidate or not candidate.content or not candidate.content.parts:
            raise ProviderError("Gemini returned no readable response")
        content = candidate.content
        if candidate.finish_reason and candidate.finish_reason != types.FinishReason.STOP:
            raise ProviderError(f"Gemini stopped with finish reason {candidate.finish_reason.value}")
        calls = [ToolCall(p.function_call.name or "", dict(p.function_call.args or {}), p.function_call.id)
                 for p in content.parts if p.function_call]
        text = "".join(p.text for p in content.parts if p.text and not p.thought)
        usage = result.usage_metadata
        return Response(Message("model", text, content), calls,
                        usage.prompt_token_count if usage else None,
                        usage.candidates_token_count if usage else None,
                        usage.total_token_count if usage else None)

    def models(self):
        try:
            page = self.client.models.list(config=types.ListModelsConfig(page_size=100))
            return [model.name for model in page.page
                    if "generateContent" in (model.supported_actions or [])]
        except errors.APIError as exc:
            raise ProviderError(f"Gemini model listing returned HTTP {exc.code}") from None
        except httpx.TransportError:
            raise ProviderError("Gemini transport error") from None
