from datetime import datetime

import pytest
from openpyxl import load_workbook

from eval.excel_study import analyze, export_excel
from tests.test_design import build_sample

HEADER = [
    "Fatura No", "Tarih", "Ülke", "Stok Kodu", "Ürün Adı", "Gerçek Ürün (1/0)",
    "Net Adet", "Birim Fiyat (GBP)", "Net Tutar (GBP)",
]


def test_export_gives_excel_the_same_rows_and_definitions(tmp_path):
    db_path = tmp_path / "rowsetta.sqlite"
    build_sample(db_path)
    output = tmp_path / "excel_study.xlsx"

    export_excel.export(db_path, output)

    book = load_workbook(output, read_only=True)
    rows = list(book["Veri"].iter_rows(values_only=True))
    assert list(rows[0]) == HEADER
    assert len(rows) == 1 + 10  # the 10 accepted fixture lines
    cancelled = next(row for row in rows[1:] if row[0] == "C1001")
    assert cancelled == ("C1001", datetime(2011, 5, 19, 10, 0), "France", "A001", "Ceramic mug", 1, -2, 2.5, -5.0)
    assert "Tanımlar" in book.sheetnames


def record(participant, first, tool, task, seconds, correct):
    return {"participant": participant, "first_tool": first, "tool": tool, "task": task,
            "seconds": str(seconds), "correct": "1" if correct else "0"}


def test_analysis_reports_time_saved_per_correctly_completed_task():
    rows = [
        record("P1", "excel", "excel", "G1", 100, True), record("P1", "excel", "rowsetta", "G1", 20, True),
        record("P1", "excel", "excel", "G2", 200, True), record("P1", "excel", "rowsetta", "G2", 30, True),
        record("P1", "excel", "excel", "G3", 300, False), record("P1", "excel", "rowsetta", "G3", 40, True),
        record("P2", "rowsetta", "excel", "G1", 80, True), record("P2", "rowsetta", "rowsetta", "G1", 25, True),
    ]

    result = analyze.analyze(rows)

    assert result["excel"] == {"correct": "3/4", "median_s": 100.0}
    assert result["rowsetta"] == {"correct": "4/4", "median_s": 27.5}
    # Only tasks both tools got right are paired: 80, 170 and 55 seconds saved.
    assert result["paired"] == {"n": 3, "median_saved_s": 80.0, "mean_saved_s": pytest.approx(101.67, abs=0.01)}
    assert result["by_first_tool"] == {"excel": 125.0, "rowsetta": 55.0}


def test_klm_adds_the_published_operator_times():
    from eval.excel_study import klm

    # M 1.35 + P 1.1 + 2 x B 0.1 + 10 x K 0.28 + R 3.0
    steps = [("M", 1, ""), ("P", 1, ""), ("B", 2, ""), ("K", 10, ""), ("R", 3.0, "")]
    assert klm.seconds(steps) == pytest.approx(8.45)


def test_rowsetta_time_is_typing_the_question_plus_the_measured_answer_time():
    from eval.excel_study import klm

    # think 1.35, click box 1.3, hands 0.4 + 3 keys 0.84 + hands 0.4, click Sor 1.3, answer 5.0,
    # read 1.35, write the answer: hands 0.4 + 1 key 0.28 + hands 0.4
    assert klm.seconds(klm.rowsetta_steps("abc", "1", 5.0)) == pytest.approx(13.02)


def test_every_excel_task_uses_known_operators_and_takes_longer_than_typing_its_answer():
    from eval.excel_study import klm

    for task, steps in klm.EXCEL_STEPS.items():
        assert {op for op, _, _ in steps} <= set(klm.OPERATORS) | {"R"}
        assert klm.seconds(steps) > klm.seconds(klm.type_text(klm.ANSWERS[task])), task


def test_comparison_uses_only_tasks_rowsetta_answered_correctly(tmp_path):
    from eval.excel_study import klm

    measured = {"G1": {"total_ms": "6000", "correct": "1"}, "G5": {"total_ms": "7000", "correct": "0"}}
    lines = klm.compare(measured)

    by_task = {line["task"]: line for line in lines}
    assert by_task["G1"]["rowsetta_s"] == pytest.approx(klm.seconds(klm.rowsetta_steps(klm.QUESTIONS["G1"], klm.ANSWERS["G1"], 6.0)))
    assert by_task["G1"]["saved_s"] == pytest.approx(by_task["G1"]["excel_s"] - by_task["G1"]["rowsetta_s"])
    assert by_task["G5"]["saved_s"] is None  # Rowsetta's answer was wrong: no time is credited
