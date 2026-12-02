import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from rowsetta.model import GeminiBackend, ModelOutputError, OllamaBackend, parse_response
from rowsetta.settings import Settings
from rowsetta.types import MODEL_RESPONSE_SCHEMA, ModelResponse

QUERY = {
    "kind": "query",
    "sql": "SELECT SUM(net_u) AS net_sales_u FROM sales WHERE country = :c1",
    "params": {"c1": "France"},
    "metric": "net_sales",
    "message": None,
}
MESSAGES = [
    {"role": "system", "content": "schema"},
    {"role": "user", "content": "Fransa'nın net satışı"},
    {"role": "assistant", "content": "{}"},
    {"role": "user", "content": "error: no such column"},
]


def test_parse_response_reads_a_query():
    assert parse_response(json.dumps(QUERY)) == ModelResponse(
        kind="query", sql=QUERY["sql"], params={"c1": "France"}, metric="net_sales", message=None,
    )


@pytest.mark.parametrize("payload", [
    "not json",
    json.dumps([QUERY]),
    json.dumps({key: value for key, value in QUERY.items() if key != "metric"}),
    json.dumps({**QUERY, "extra": 1}),
    json.dumps({**QUERY, "kind": "answer"}),
    json.dumps({**QUERY, "sql": None}),
    json.dumps({**QUERY, "sql": "  "}),
    json.dumps({**QUERY, "params": {"c1": True}}),
    json.dumps({**QUERY, "params": {"c1": 1.5}}),
    json.dumps({**QUERY, "params": ["France"]}),
    json.dumps({**QUERY, "metric": "profit"}),
    json.dumps({"kind": "clarify", "sql": None, "params": {}, "metric": None, "message": None}),
])
def test_parse_response_rejects_output_outside_the_schema(payload):
    with pytest.raises(ModelOutputError):
        parse_response(payload)


def test_parse_response_drops_placeholder_prefixes_from_param_names():
    # qwen3:8b wrote {":start": ...} for `:start` in the SQL; SQLite binds the bare name.
    response = parse_response(json.dumps({**QUERY, "params": {":start": "2011-05-01", "@end": "2011-06-01", "$c1": "France"}}))
    assert response.params == {"start": "2011-05-01", "end": "2011-06-01", "c1": "France"}


def test_parse_response_rejects_param_names_that_collide_after_dropping_prefixes():
    with pytest.raises(ModelOutputError):
        parse_response(json.dumps({**QUERY, "params": {":c1": "France", "c1": "Germany"}}))


def test_parse_response_accepts_clarify_with_a_message():
    response = parse_response(json.dumps(
        {"kind": "clarify", "sql": None, "params": {}, "metric": None, "message": "Adet mi, tutar mı?"}
    ))
    assert (response.kind, response.message) == ("clarify", "Adet mi, tutar mı?")


class FakeOllama:
    def __init__(self, content):
        self.content = content
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        return {"message": {"role": "assistant", "content": self.content}, "prompt_eval_count": 120, "eval_count": 40}


def test_ollama_backend_requests_structured_output_at_temperature_zero_without_thinking():
    client = FakeOllama(json.dumps(QUERY))
    backend = OllamaBackend(Settings(ollama_model="qwen-test"), client=client)

    response, call = backend.generate(MESSAGES)

    # Thinking made qwen3:8b exceed the 60 s model timeout on 7 of 10 pilot questions.
    assert client.calls == [{
        "model": "qwen-test", "messages": MESSAGES, "format": MODEL_RESPONSE_SCHEMA,
        "options": {"temperature": 0}, "think": False, "stream": False,
    }]
    assert response.sql == QUERY["sql"]
    assert (call.backend, call.model, call.input_tokens, call.output_tokens) == ("ollama", "qwen-test", 120, 40)
    assert call.latency_ms >= 0


def test_ollama_backend_reports_invalid_output():
    backend = OllamaBackend(Settings(), client=FakeOllama("I think the answer is 42"))
    with pytest.raises(ModelOutputError):
        backend.generate(MESSAGES)


def test_ollama_stream_assembles_json_and_uses_final_token_counts():
    content = json.dumps(QUERY)
    chunks = [
        {"message": {"content": content[:25]}, "done": False},
        {"message": {"content": content[25:]}, "done": False},
        {"message": {"role": "assistant"}, "done": True, "prompt_eval_count": 12, "eval_count": 7},
    ]
    client = Mock()
    client.chat.return_value = iter(chunks)
    response, call = OllamaBackend(Settings(ollama_stream=True), client=client).generate(MESSAGES)
    assert client.chat.call_args.kwargs["stream"] is True
    assert response == parse_response(content)
    assert (call.input_tokens, call.output_tokens) == (12, 7)


@pytest.mark.parametrize("chunks", [
    [],
    [{"message": {"content": json.dumps(QUERY)}, "done": False}],
    [{"message": {"content": ""}, "done": True}],
])
def test_ollama_stream_rejects_incomplete_or_empty_output(chunks):
    client = Mock()
    client.chat.return_value = iter(chunks)
    backend = OllamaBackend(Settings(ollama_stream=True), client=client)
    with pytest.raises(ModelOutputError):
        backend.generate(MESSAGES)


class FakeGemini:
    def __init__(self, text):
        self.text = text
        self.calls = []
        self.models = self

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        usage = SimpleNamespace(prompt_token_count=200, candidates_token_count=50)
        return SimpleNamespace(text=self.text, usage_metadata=usage)


def test_gemini_backend_maps_roles_and_requests_json_output():
    client = FakeGemini(json.dumps(QUERY))
    backend = GeminiBackend(Settings(gemini_api_key="test-key", gemini_model="gemini-test"), client=client)

    response, call = backend.generate(MESSAGES)

    (request,) = client.calls
    assert request["model"] == "gemini-test"
    assert [(content.role, content.parts[0].text) for content in request["contents"]] == [
        ("user", "Fransa'nın net satışı"), ("model", "{}"), ("user", "error: no such column"),
    ]
    config = request["config"]
    assert config.system_instruction == "schema"
    assert config.response_mime_type == "application/json"
    assert config.response_json_schema == MODEL_RESPONSE_SCHEMA
    assert config.temperature == 0
    assert response.params == {"c1": "France"}
    assert (call.backend, call.model, call.input_tokens, call.output_tokens) == ("gemini", "gemini-test", 200, 50)


def test_gemini_backend_requires_an_api_key():
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        GeminiBackend(Settings(gemini_api_key=None), client=FakeGemini("{}"))


class FakeClock:
    """time.monotonic and time.sleep that only move when the code sleeps or a call takes time."""

    def __init__(self):
        self.now = 1000.0
        self.sleeps = []

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(round(seconds, 3))
        self.now += seconds


class RateLimited(Exception):
    code = 429  # google.genai.errors.ClientError carries the HTTP status as .code


class ScriptedGemini(FakeGemini):
    def __init__(self, text, failures=(), call_seconds=0.0, clock=None):
        super().__init__(text)
        self.failures, self.call_seconds, self.clock = list(failures), call_seconds, clock

    def generate_content(self, **kwargs):
        self.clock.now += self.call_seconds
        if self.failures:
            self.calls.append(kwargs)
            raise self.failures.pop(0)
        return super().generate_content(**kwargs)


def gemini(client, clock):
    return GeminiBackend(
        Settings(gemini_api_key="test-key", gemini_model="gemini-test"), client=client,
        sleep=clock.sleep, clock=clock.monotonic,
    )


def test_gemini_backend_spaces_calls_for_the_free_tier_minute_limit():
    clock = FakeClock()
    backend = gemini(ScriptedGemini(json.dumps(QUERY), call_seconds=1.0, clock=clock), clock)

    backend.generate(MESSAGES)
    backend.generate(MESSAGES)

    # 15 requests per minute: at least 4.5 s from one call's start to the next; the call itself took 1 s.
    assert clock.sleeps == [3.5]


def test_gemini_backend_retries_a_rate_limit_and_reports_only_the_successful_call_time():
    clock = FakeClock()
    client = ScriptedGemini(json.dumps(QUERY), failures=[RateLimited(), RateLimited()], call_seconds=2.0, clock=clock)

    response, call = gemini(client, clock).generate(MESSAGES)

    assert response.sql == QUERY["sql"]
    assert clock.sleeps == [10, 20]
    assert len(client.calls) == 3
    assert call.latency_ms == pytest.approx(2000.0)


def test_gemini_backend_gives_up_after_three_retries():
    clock = FakeClock()
    client = ScriptedGemini(json.dumps(QUERY), failures=[RateLimited()] * 4, clock=clock)
    with pytest.raises(RateLimited):
        gemini(client, clock).generate(MESSAGES)
    assert clock.sleeps == [10, 20, 40]


def test_gemini_backend_does_not_retry_other_errors():
    clock = FakeClock()
    client = ScriptedGemini(json.dumps(QUERY), failures=[ValueError("bad schema")], clock=clock)
    with pytest.raises(ValueError):
        gemini(client, clock).generate(MESSAGES)
    assert clock.sleeps == []
