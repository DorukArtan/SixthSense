from pathlib import Path

from streamlit.testing.v1 import AppTest

from rowsetta import pipeline
from rowsetta.types import Answer

APP = Path(__file__).resolve().parent.parent / "app.py"
QUESTION = "Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır"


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
