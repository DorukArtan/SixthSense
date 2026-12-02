"""Step 4 - Model client with two backends.

Owner: Muhammed Said Tosun

OllamaBackend: local model through Ollama structured outputs, temperature 0.
GeminiBackend: commercial alternative (method E); key from GEMINI_API_KEY.
Both return a ModelResponse validated against MODEL_RESPONSE_SCHEMA plus a
ModelCall record (latency, token counts when the backend reports them).
Messages use the chat format [{"role": "system" | "user" | "assistant", "content": str}].
"""

from __future__ import annotations

import json
import time
from time import perf_counter
from typing import Any, Protocol

from rowsetta.settings import Settings
from rowsetta.types import MODEL_RESPONSE_SCHEMA, ModelCall, ModelResponse

RESPONSE_KINDS = MODEL_RESPONSE_SCHEMA["properties"]["kind"]["enum"]
METRICS = MODEL_RESPONSE_SCHEMA["properties"]["metric"]["enum"]


class ModelOutputError(ValueError):
    """The model answered, but not with a response that matches MODEL_RESPONSE_SCHEMA."""


class ModelBackend(Protocol):
    name: str
    model: str

    def generate(self, messages: list[dict]) -> tuple[ModelResponse, ModelCall]: ...


def _optional_text(value: Any, field: str) -> str | None:
    if value is not None and not isinstance(value, str):
        raise ModelOutputError(f"{field} must be a string or null.")
    return value


def parse_response(text: str) -> ModelResponse:
    """Validate the model's JSON text against MODEL_RESPONSE_SCHEMA."""
    try:
        data = json.loads(text)
    except (TypeError, json.JSONDecodeError) as error:
        raise ModelOutputError(f"The model did not return JSON: {error}") from error
    if not isinstance(data, dict):
        raise ModelOutputError("The model response must be a JSON object.")
    expected = set(MODEL_RESPONSE_SCHEMA["required"])
    if set(data) != expected:
        raise ModelOutputError(f"The model response must have exactly the keys {', '.join(sorted(expected))}.")

    kind, metric, params = data["kind"], data["metric"], data["params"]
    sql = _optional_text(data["sql"], "sql")
    message = _optional_text(data["message"], "message")
    if kind not in RESPONSE_KINDS:
        raise ModelOutputError(f"Unknown response kind {kind!r}.")
    if metric not in METRICS:
        raise ModelOutputError(f"Unknown metric {metric!r}.")
    # bool is a subclass of int, but a JSON true/false is not a valid SQL parameter here.
    if not isinstance(params, dict) or any(
        not isinstance(key, str) or isinstance(value, bool) or not isinstance(value, (str, int))
        for key, value in params.items()
    ):
        raise ModelOutputError("params must map names to strings or integers.")
    # Some models key params by the placeholder (":start"); SQLite binds the bare name ("start").
    names = {key.lstrip(":@$"): value for key, value in params.items()}
    if len(names) != len(params):
        raise ModelOutputError("Two params have the same name once ':', '@' or '$' is dropped.")
    params = names
    if kind == "query" and not (sql and sql.strip()):
        raise ModelOutputError("A query response needs SQL.")
    if kind != "query" and not (message and message.strip()):
        raise ModelOutputError(f"A {kind} response needs a message.")
    return ModelResponse(kind=kind, sql=sql, params=params, metric=metric, message=message)


class OllamaBackend:
    name = "ollama"

    def __init__(self, settings: Settings, client: Any = None):
        self.model = settings.ollama_model
        self.host = settings.ollama_host
        self.stream = settings.ollama_stream
        if client is None:
            import ollama

            client = ollama.Client(host=self.host, timeout=settings.model_timeout_s)
        self.client = client

    def generate(self, messages: list[dict]) -> tuple[ModelResponse, ModelCall]:
        started = perf_counter()
        # think=False: with thinking on, qwen3:8b took over 60 s on most pilot questions.
        result = self.client.chat(
            model=self.model, messages=messages, format=MODEL_RESPONSE_SCHEMA,
            options={"temperature": 0}, think=False, stream=self.stream,
        )
        if self.stream:
            fragments = []
            for reply in result:
                fragments.append(reply["message"].get("content") or "")
                if reply.get("done"):
                    break
            else:
                raise ModelOutputError("Ollama stream ended before the final response.")
            content = "".join(fragments)
        else:
            reply = result
            content = reply["message"]["content"]
        call = ModelCall(
            self.name, self.model, latency_ms=(perf_counter() - started) * 1000,
            input_tokens=reply.get("prompt_eval_count"), output_tokens=reply.get("eval_count"),
        )
        return parse_response(content), call


class GeminiBackend:
    """Gemini on the free tier: calls are spaced for 15 requests per minute and a rate-limit
    error (HTTP 429) is retried after 10, 20 and 40 s. A daily quota still ends in an error."""

    name = "gemini"
    MIN_INTERVAL_S = 4.5  # 60 s / 15 RPM, with a little room
    RETRY_DELAYS_S = (10, 20, 40)

    def __init__(self, settings: Settings, client: Any = None, *, sleep=time.sleep, clock=time.monotonic):
        if not settings.gemini_api_key:
            raise RuntimeError("GEMINI_API_KEY is not set (see .env.example)")
        self.model = settings.gemini_model
        self.api_key = settings.gemini_api_key
        if client is None:
            from google import genai
            from google.genai import types

            timeout_ms = int(settings.model_timeout_s * 1000)
            client = genai.Client(api_key=self.api_key, http_options=types.HttpOptions(timeout=timeout_ms))
        self.client = client
        self.sleep, self.clock = sleep, clock
        self.last_call: float | None = None

    def _call(self, **request):
        """One request, spaced from the previous one and retried on HTTP 429. Returns (reply, seconds)."""
        for retry in range(len(self.RETRY_DELAYS_S) + 1):
            if self.last_call is not None:
                wait = self.MIN_INTERVAL_S - (self.clock() - self.last_call)
                if wait > 0:
                    self.sleep(wait)
            self.last_call = started = self.clock()
            try:
                reply = self.client.models.generate_content(**request)
                return reply, self.clock() - started
            except Exception as error:
                if getattr(error, "code", None) != 429 or retry == len(self.RETRY_DELAYS_S):
                    raise
                self.sleep(self.RETRY_DELAYS_S[retry])

    def generate(self, messages: list[dict]) -> tuple[ModelResponse, ModelCall]:
        from google.genai import types

        system = "\n\n".join(message["content"] for message in messages if message["role"] == "system")
        contents = [
            types.Content(role="model" if message["role"] == "assistant" else "user", parts=[types.Part(text=message["content"])])
            for message in messages
            if message["role"] != "system"
        ]
        config = types.GenerateContentConfig(
            system_instruction=system or None,
            response_mime_type="application/json",
            response_json_schema=MODEL_RESPONSE_SCHEMA,
            temperature=0,
        )
        # Latency is the successful request only, not the waits the free tier imposes.
        reply, seconds = self._call(model=self.model, contents=contents, config=config)
        usage = getattr(reply, "usage_metadata", None)
        call = ModelCall(
            self.name, self.model, latency_ms=seconds * 1000,
            input_tokens=getattr(usage, "prompt_token_count", None),
            output_tokens=getattr(usage, "candidates_token_count", None),
        )
        return parse_response(reply.text), call


def make_backend(settings: Settings) -> ModelBackend:
    if settings.backend == "gemini":
        return GeminiBackend(settings)
    return OllamaBackend(settings)
