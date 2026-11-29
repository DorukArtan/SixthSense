from eval import run, summarize


def row(question_id, method, kind, category, correct, attempts=1, first=None, total_ms=1000.0, tokens=(None, None)):
    return {
        "id": question_id, "method": method, "category": category, "question": "q", "expected_kind": kind,
        "ordered": 0, "status": "ok", "correct": int(correct),
        "first_attempt_correct": int(correct if first is None else first), "failure_reason": "",
        "attempts": attempts, "model_calls": attempts, "input_tokens": tokens[0], "output_tokens": tokens[1],
        "linking_ms": 1.0, "model_ms": 900.0, "sql_ms": 10.0, "total_ms": total_ms, "prompt_version": "1.4",
        "backend": "ollama", "model_id": "m", "dataset_sha256": "d", "questions_sha256": "q",
        "truncated": 0, "row_count": 1, "gold_row_count": 1, "sql": "", "params": "{}", "message": "",
    }


def test_summary_counts_accuracy_repairs_latency_and_tokens(tmp_path):
    rows = [
        row("T1", "D", "query", "filter_group", True, total_ms=1000, tokens=(100, 10)),
        row("T2", "D", "query", "ranking", True, attempts=2, first=False, total_ms=3000, tokens=(200, 20)),
        row("T3", "D", "query", "ranking", False, attempts=2, first=False, total_ms=5000, tokens=(300, 30)),
        row("T4", "D", "clarify", "ambiguous", True, attempts=0, total_ms=2),
        row("T5", "D", "unsupported", "unsupported", False, total_ms=4000, tokens=(50, 5)),
    ]
    path = run.write_results(rows, "D", tmp_path)

    (line,) = summarize.summarize([path])

    assert line["method"] == "D"
    assert line["accuracy"] == "2/3"
    assert line["first_attempt"] == "1/3"
    assert line["clarify"] == "1/1"
    assert line["unsupported"] == "0/1"
    assert line["repaired"] == "1/2"  # two answers needed a repair, one of them ended correct
    assert line["median_s"] == 3.0
    assert line["p95_s"] == 4.8
    assert (line["input_tokens"], line["output_tokens"]) == (650, 65)
    assert line["by_category"] == {"filter_group": "1/1", "ranking": "1/2"}


def test_latest_results_per_method(tmp_path):
    first = run.write_results([row("T1", "A", "query", "filter_group", False)], "A", tmp_path)
    second = run.write_results([row("T1", "A", "query", "filter_group", True)], "A", tmp_path)
    run.write_results([row("T1", "B", "query", "filter_group", True)], "B", tmp_path)

    assert summarize.latest(tmp_path, "AB") == [second, tmp_path / sorted(p.name for p in tmp_path.glob("B_*.csv"))[-1]]
    assert first != second
