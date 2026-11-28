import csv
import json

from eval import pilot, run
from rowsetta.settings import Settings
from rowsetta.types import ModelCall, ModelResponse
from tests.test_design import FIXTURES, MAY, build_sample

COUNTRY_SQL = (FIXTURES / "country_net.sql").read_text(encoding="utf-8")


def questions_file(path):
    records = [
        {"id": "Q1", "category": "filter_group", "question": "Mayıs 2011 Fransa ve Almanya", "expected_kind": "query",
         "gold_sql": COUNTRY_SQL, "gold_params": MAY, "ordered": True},
        {"id": "Q2", "category": "filter_group", "question": "Mayıs 2011 toplam", "expected_kind": "query",
         "gold_sql": "SELECT SUM(net_u) AS net_sales_u FROM sales", "gold_params": {}, "ordered": False},
        {"id": "Q3", "category": "ambiguous", "question": "En iyi ürün?", "expected_kind": "clarify"},
        {"id": "Q4", "category": "unsupported", "question": "Stok?", "expected_kind": "unsupported"},
    ]
    path.write_text("".join(json.dumps(record, ensure_ascii=False) + "\n" for record in records), encoding="utf-8")
    return path


class ScriptedBackend:
    """Answers Q1 correctly, Q2 with a bad column, Q3 with clarify and fails on Q4."""

    name = "scripted"
    model = "scripted-model"

    def generate(self, messages):
        question = messages[-1]["content"]
        call = ModelCall(self.name, self.model, latency_ms=10.0, input_tokens=100, output_tokens=20)
        if "Fransa" in question:
            # Same rows as the gold query, columns in another order.
            sql = COUNTRY_SQL.replace("SELECT country, SUM(net_u) AS net_sales_u", "SELECT SUM(net_u) AS net_sales_u, country")
            return ModelResponse("query", sql=sql, params=MAY, metric="net_sales"), call
        if "toplam" in question:
            return ModelResponse("query", sql="SELECT SUM(missing) FROM sales", params={}, metric="net_sales"), call
        if "En iyi" in question:
            return ModelResponse("clarify", message="Adet mi, tutar mı?"), call
        raise ConnectionError("model is not running")


def test_pilot_scores_each_question_and_keeps_going_after_failures(tmp_path):
    db_path = tmp_path / "rowsetta.sqlite"
    build_sample(db_path)
    settings = Settings(db_path=db_path)
    questions, _ = run.load_questions(questions_file(tmp_path / "dev.jsonl"))

    rows = pilot.run_pilot(questions, [ScriptedBackend()], settings)

    assert [(row["id"], row["status"], row["correct"]) for row in rows] == [
        ("Q1", "ok", 1), ("Q2", "column", 0), ("Q3", "clarify", 1), ("Q4", "error", 0),
    ]
    assert rows[3]["message"] == "ConnectionError: model is not running"
    assert rows[0]["model"] == "scripted-model"
    assert (rows[0]["input_tokens"], rows[0]["output_tokens"]) == (100, 20)

    summary = pilot.summarize(rows)
    assert summary == [{
        "model": "scripted-model", "questions": 4, "correct": 2, "query_correct": "1/2",
        "behaviour_correct": "1/2", "median_model_ms": 10.0,
    }]


def test_pilot_cli_writes_a_csv(tmp_path, monkeypatch, capsys):
    db_path = tmp_path / "rowsetta.sqlite"
    build_sample(db_path)
    monkeypatch.setenv("ROWSETTA_DB", str(db_path))
    monkeypatch.setattr(pilot, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(pilot, "make_backends", lambda settings, ollama, gemini: [ScriptedBackend()])

    assert pilot.main(["--questions", str(questions_file(tmp_path / "dev.jsonl")), "--ollama", "any"]) == 0

    (output,) = (tmp_path / "results").glob("pilot_*.csv")
    with output.open(encoding="utf-8", newline="") as stream:
        assert [row["id"] for row in csv.DictReader(stream)] == ["Q1", "Q2", "Q3", "Q4"]
    assert "scripted-model" in capsys.readouterr().out
