import pytest

from rowsetta import pipeline
from rowsetta.model import ModelOutputError
from rowsetta.settings import Settings
from rowsetta.types import ModelCall, ModelResponse
from tests.test_design import FIXTURES, MAY, build_sample

COUNTRY_SQL = (FIXTURES / "country_net.sql").read_text(encoding="utf-8")
QUESTION = "Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır"
GOOD = ModelResponse("query", sql=COUNTRY_SQL, params=MAY, metric="net_sales")
BAD_COLUMN = ModelResponse("query", sql="SELECT SUM(missing) FROM sales", params={}, metric="net_sales")


class Scripted:
    """Returns the given responses in order and records the messages it was sent."""

    name = "scripted"
    model = "scripted-model"

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []

    def generate(self, messages):
        self.requests.append(messages)
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response, ModelCall(self.name, self.model, latency_ms=5.0, input_tokens=10, output_tokens=2)


@pytest.fixture
def settings(tmp_path):
    path = tmp_path / "rowsetta.sqlite"
    build_sample(path)
    return Settings(db_path=path)


def ask(question, settings, *responses, method="D"):
    backend = Scripted(*responses)
    return pipeline.answer(question, settings, method=method, backend=backend), backend


def test_a_valid_query_is_executed(settings):
    answer, backend = ask(QUESTION, settings, GOOD)

    assert answer.status == "ok"
    assert (answer.columns, answer.rows) == (["country", "net_sales_u"], [("France", 325000), ("Germany", 181250)])
    assert (answer.sql, answer.params) == (COUNTRY_SQL, MAY)
    assert (answer.attempts, len(answer.model_calls)) == (1, 1)
    assert {"linking", "model", "sql", "total"} <= answer.timings_ms.keys()
    assert "France" in backend.requests[0][-1]["content"]  # method D sends the linked values


@pytest.mark.parametrize(("question", "status", "text"), [
    ("2011'de en iyi ürünümüz hangisiydi?", "clarify", "adede göre"),
    ("Aralık ayında net satış ne kadar?", "clarify", "dönem"),
    ("Kasım 2011'de hangi ürünlerin stoğu azaldı?", "unsupported", "stok seviyesi"),
])
def test_linking_answers_without_calling_the_model(settings, question, status, text):
    answer, backend = ask(question, settings)  # no scripted response: a model call would fail
    assert (answer.status, answer.attempts, backend.requests) == (status, 0, [])
    assert text in answer.message


def test_method_b_skips_linking_and_asks_the_model(settings):
    clarify = ModelResponse("clarify", message="Adet mi, tutar mı?")
    answer, backend = ask("2011'de en iyi ürünümüz hangisiydi?", settings, clarify, method="B")
    assert (answer.status, answer.message, answer.attempts) == ("clarify", "Adet mi, tutar mı?", 1)
    assert len(backend.requests) == 1


def test_method_d_repairs_a_repairable_error_once(settings):
    answer, backend = ask(QUESTION, settings, BAD_COLUMN, GOOD)

    assert (answer.status, answer.attempts, len(answer.model_calls)) == ("ok", 2, 2)
    repair_request = backend.requests[1][-1]["content"]
    assert "SELECT SUM(missing) FROM sales" in repair_request and "no such column" in repair_request


def test_method_d_stops_after_a_second_failure(settings):
    second = ModelResponse("query", sql="SELECT SUM(still_missing) FROM sales", params={}, metric="net_sales")
    answer, _ = ask(QUESTION, settings, BAD_COLUMN, second)
    assert (answer.status, answer.attempts, answer.sql) == ("error", 2, second.sql)


def test_method_c_has_no_repair(settings):
    answer, backend = ask(QUESTION, settings, BAD_COLUMN, GOOD, method="C")
    assert (answer.status, answer.attempts, len(backend.requests)) == ("error", 1, 1)


def test_a_policy_rejection_is_not_repaired(settings):
    write = ModelResponse("query", sql="DELETE FROM sales", params={}, metric=None)
    answer, backend = ask(QUESTION, settings, write, GOOD)
    assert (answer.status, answer.attempts, len(backend.requests)) == ("error", 1, 1)
    assert answer.sql == "DELETE FROM sales"


@pytest.mark.parametrize("failure", [ConnectionError("connection refused"), ModelOutputError("not JSON")])
def test_a_model_failure_is_an_error_answer(settings, failure):
    answer, _ = ask(QUESTION, settings, failure)
    assert (answer.status, answer.attempts, answer.model_calls) == ("error", 1, [])
    assert answer.message


def test_a_model_clarification_is_returned(settings):
    answer, _ = ask(QUESTION, settings, ModelResponse("clarify", message="Hangi ülkeler?"))
    assert (answer.status, answer.message, answer.sql) == ("clarify", "Hangi ülkeler?", None)


def test_a_total_over_no_rows_is_empty(settings):
    total = ModelResponse(
        "query", sql="SELECT SUM(net_u) AS net_sales_u FROM sales WHERE invoice_at >= :start AND invoice_at < :end",
        params={"start": "2010-12-01 00:00:00", "end": "2011-01-01 00:00:00"}, metric="net_sales",
    )
    answer, _ = ask("Aralık 2010 net satış", settings, total)
    assert (answer.status, answer.rows, answer.chart) == ("empty", [(None,)], None)


def test_a_clarification_offers_the_choices(settings):
    answer, _ = ask("2011'de en iyi ürünümüz hangisiydi?", settings)
    assert answer.options == {"metric": ["sold_qty", "net_sales"]}


def test_chosen_metric_and_year_reach_the_prompt(settings):
    backend = Scripted(GOOD)
    answer = pipeline.answer(
        "Aralık'ta en çok satan ürün hangisi?", settings, backend=backend, choices={"metric": "sold_qty", "year": 2011},
    )
    assert answer.status == "ok"
    question = backend.requests[0][-1]["content"]
    assert "sold_qty" in question and "2011-12-01 00:00:00" in question


def test_one_backend_serves_every_question_with_the_same_settings(settings, monkeypatch):
    # The Gemini free tier spaces calls inside one backend, so questions must share it.
    built = []

    def make_backend(settings):
        built.append(settings)
        return Scripted(GOOD, GOOD)

    monkeypatch.setattr(pipeline, "make_backend", make_backend)
    pipeline.backend_for.cache_clear()
    pipeline.answer(QUESTION, settings)
    pipeline.answer(QUESTION, settings)
    assert len(built) == 1
