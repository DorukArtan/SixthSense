from pathlib import Path
from unittest.mock import Mock

import pytest
from streamlit.testing.v1 import AppTest

from rowsetta import pipeline
from rowsetta.types import Answer

APP = Path(__file__).resolve().parent.parent / "app.py"
QUESTION = "Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır"


def submit(monkeypatch, result):
    monkeypatch.setattr(pipeline, "answer", lambda question, settings, *, method="D": result)
    app = AppTest.from_file(str(APP)).run()
    app.text_input[0].input(QUESTION)
    app.button[0].click().run()
    return app


@pytest.mark.parametrize(("backend", "timeout_s"), [("ollama", 120), ("gemini", 60)])
def test_app_allows_extra_time_for_local_model_startup(monkeypatch, backend, timeout_s):
    monkeypatch.setenv("ROWSETTA_BACKEND", backend)
    answer = Mock(return_value=Answer("ok", QUESTION))
    monkeypatch.setattr(pipeline, "answer", answer)
    app = AppTest.from_file(str(APP)).run()
    app.text_input[0].input(QUESTION)
    app.button[0].click().run()
    settings = answer.call_args.args[1]
    assert settings.model_timeout_s == timeout_s
    assert settings.ollama_stream == (backend == "ollama")


def test_a_single_total_is_shown_as_a_gbp_value_card(monkeypatch):
    app = submit(monkeypatch, Answer(
        "ok", QUESTION, sql="SELECT 1", columns=["net_sales_u"], rows=[(175270800,)], chart="value",
    ))
    assert [(metric.label, metric.value) for metric in app.metric] == [("Net satış tutarı (GBP)", "£17,527.08")]


def test_a_ranking_is_drawn_as_a_chart_next_to_the_gbp_table(monkeypatch):
    app = submit(monkeypatch, Answer(
        "ok", QUESTION, sql="SELECT 1", columns=["country", "net_sales_u"],
        rows=[("Germany", 255713500), ("France", 175270800)], chart="bar",
    ))
    assert len(app.get("vega_lite_chart")) == 1  # Altair charts
    table = app.dataframe[0].value
    assert list(table.columns) == ["country", "net_sales (GBP)"]
    assert float(table["net_sales (GBP)"][0]) == 25571.35


def test_model_runs_once_per_submitted_question(monkeypatch):
    calls = []

    def fake_answer(question, settings, *, method="D"):
        calls.append(question)
        return Answer("ok", question, sql="SELECT 1 AS n", columns=["n"], rows=[(1,)])

    monkeypatch.setattr(pipeline, "answer", fake_answer)
    app = AppTest.from_file(str(APP)).run()

    app.text_input[0].input(QUESTION).run()
    assert calls == []  # typing alone must not call the model

    app.text_input[0].input(QUESTION)
    app.button[0].click().run()
    app.run()  # any later rerun, e.g. a widget change
    assert calls == [QUESTION]
    assert len(app.dataframe) == 1  # the answer is still on screen after the rerun
    assert app.text_input(key="question_input").value == ""
    assert app.session_state["question_history"] == [QUESTION]

    next_question = "2011 yılının aylık net satışlarını göster"
    app.text_input(key="question_input").input(next_question)
    app.button[0].click().run()
    assert calls == [QUESTION, next_question]
    assert app.text_input(key="question_input").value == ""
    assert app.session_state["question_history"] == [QUESTION, next_question]
    assert QUESTION in [element.value for element in app.text]


def test_clicking_example_submits_it_and_clears_the_draft(monkeypatch):
    answer = Mock(return_value=Answer("ok", QUESTION))
    monkeypatch.setattr(pipeline, "answer", answer)
    app = AppTest.from_file(str(APP)).run()

    app.text_input(key="question_input").input("Taslak soru").run()
    answer.assert_not_called()
    app.button(key="example-0").click().run()

    assert answer.call_count == 1
    assert answer.call_args.args[0] == QUESTION
    assert app.text_input(key="question_input").value == ""
    assert app.session_state["question_history"] == [QUESTION]


def test_a_clarification_button_reruns_the_question_with_the_choice(monkeypatch):
    calls = []

    def fake_answer(question, settings, *, method="D", choices=None):
        calls.append(dict(choices or {}))
        if not choices:
            return Answer("clarify", question, message="Adet mi, tutar mı?", options={"metric": ["sold_qty", "net_sales"]})
        return Answer("ok", question, sql="SELECT 1", columns=["sold_qty"], rows=[(5,)], chart="value")

    monkeypatch.setattr(pipeline, "answer", fake_answer)
    app = AppTest.from_file(str(APP)).run()
    app.text_input[0].input("2011'de en iyi ürünümüz hangisiydi?")
    app.button[0].click().run()

    labels = [button.label for button in app.button if button.key and button.key.startswith("choice-")]
    assert labels == ["Satılan adet", "Net satış tutarı"]
    app.button(key="choice-metric-sold_qty").click().run()

    assert calls == [{}, {"metric": "sold_qty"}]
    assert [metric.value for metric in app.metric] == ["5"]
    assert app.session_state["question_history"] == ["2011'de en iyi ürünümüz hangisiydi?"]
