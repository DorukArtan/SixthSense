"""Summarise eval/results CSVs into the comparison table for the report (R5, R6).

Owner: Mehmet Doruk Artan (written with Muhammed Said Tosun on 29 November)
Usage: python eval/summarize.py                 # latest CSV of each method A-E
       python eval/summarize.py eval/results/D_....csv eval/results/E_....csv

Every number in the report's result tables should come from this output.
Latency is end-to-end per question (total_ms); "repaired" counts answers that used
the second attempt and how many of them ended correct.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from statistics import median, quantiles

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "eval" / "results"
CATEGORIES = ("filter_group", "ranking", "temporal_credit")


def latest(directory: Path, methods: str) -> list[Path]:
    paths = []
    for method in methods:
        found = sorted(directory.glob(f"{method}_*.csv"))
        if found:
            paths.append(found[-1])
    return paths


def _ratio(rows: list[dict], field: str = "correct") -> str:
    return f"{sum(row[field] == '1' for row in rows)}/{len(rows)}"


def _tokens(rows: list[dict], field: str) -> int | None:
    values = [int(row[field]) for row in rows if row[field] not in ("", None)]
    return sum(values) if values else None


def summarize(paths: list[Path]) -> list[dict]:
    lines = []
    for path in paths:
        with path.open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        queries = [row for row in rows if row["expected_kind"] == "query"]
        repaired = [row for row in rows if row["attempts"] == "2"]
        seconds = sorted(float(row["total_ms"]) / 1000 for row in rows if row["total_ms"])
        lines.append({
            "method": rows[0]["method"],
            "file": path.name,
            "prompt": rows[0]["prompt_version"],
            "model": rows[0]["model_id"],
            "questions_sha256": rows[0]["questions_sha256"][:12],
            "accuracy": _ratio(queries),
            "first_attempt": _ratio(queries, "first_attempt_correct"),
            "clarify": _ratio([row for row in rows if row["expected_kind"] == "clarify"]),
            "unsupported": _ratio([row for row in rows if row["expected_kind"] == "unsupported"]),
            "repaired": _ratio(repaired),
            "median_s": round(median(seconds), 1) if seconds else None,
            "p95_s": round(quantiles(seconds, n=100, method="inclusive")[94], 1) if len(seconds) > 1 else None,
            "input_tokens": _tokens(rows, "input_tokens"),
            "output_tokens": _tokens(rows, "output_tokens"),
            "by_category": {
                category: _ratio(group) for category in CATEGORIES
                if (group := [row for row in queries if row["category"] == category])
            },
        })
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarise evaluation result CSVs.")
    parser.add_argument("files", nargs="*", type=Path)
    parser.add_argument("--methods", default="ABCDE")
    args = parser.parse_args(argv)
    paths = args.files or latest(RESULTS_DIR, args.methods)
    if not paths:
        print("No result files found.", file=sys.stderr)
        return 1
    lines = summarize(paths)
    if len({line["questions_sha256"] for line in lines}) > 1:
        print("Warning: the files were scored on different question sets.", file=sys.stderr)
    print("| Yöntem | Doğruluk | İlk deneme | Açıklama | Kapsam dışı | Düzeltilen | Medyan sn | p95 sn | Girdi token | Çıktı token | Prompt | Model |")
    print("| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |")
    for line in lines:
        print(" | ".join([
            f"| {line['method']}", line["accuracy"], line["first_attempt"], line["clarify"], line["unsupported"],
            line["repaired"], str(line["median_s"]), str(line["p95_s"]), str(line["input_tokens"] or "-"),
            str(line["output_tokens"] or "-"), line["prompt"] or "-", (line["model"] or "-") + " |",
        ]))
    print()
    for line in lines:
        categories = ", ".join(f"{name} {ratio}" for name, ratio in line["by_category"].items())
        print(f"{line['method']}: {categories} · {line['file']} · questions {line['questions_sha256']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
