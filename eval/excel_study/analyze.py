"""Analyse the Excel vs Rowsetta timing study (R7).

Owner: Nilsu Kına (written with Muhammed Said Tosun on 29 November)
Usage: python eval/excel_study/analyze.py eval/excel_study/sessions.csv

Input columns: participant, first_tool (excel | rowsetta), tool, task, seconds, correct (1 | 0).
The gain is measured on pairs: the same participant and task solved correctly with both
tools; saved seconds = Excel time - Rowsetta time.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from statistics import mean, median

TOOLS = ("excel", "rowsetta")


def analyze(rows: list[dict]) -> dict:
    result = {}
    for tool in TOOLS:
        mine = [row for row in rows if row["tool"] == tool]
        correct = [float(row["seconds"]) for row in mine if row["correct"] == "1"]
        result[tool] = {"correct": f"{len(correct)}/{len(mine)}", "median_s": median(correct) if correct else None}

    times = {(row["participant"], row["task"], row["tool"]): row for row in rows}
    pairs = []
    for (participant, task, tool), row in times.items():
        other = times.get((participant, task, "rowsetta"))
        if tool == "excel" and other and row["correct"] == "1" and other["correct"] == "1":
            pairs.append((row["first_tool"], float(row["seconds"]) - float(other["seconds"])))
    saved = [seconds for _, seconds in pairs]
    result["paired"] = {
        "n": len(pairs),
        "median_saved_s": median(saved) if saved else None,
        "mean_saved_s": round(mean(saved), 2) if saved else None,
    }
    result["by_first_tool"] = {
        first: median(group) for first in TOOLS if (group := [s for f, s in pairs if f == first])
    }
    return result


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__, file=sys.stderr)
        return 1
    with Path(argv[0]).open(encoding="utf-8-sig", newline="") as stream:
        result = analyze(list(csv.DictReader(stream)))
    for tool in TOOLS:
        print(f"{tool}: doğru {result[tool]['correct']}, doğru görevlerde medyan {result[tool]['median_s']} sn")
    paired = result["paired"]
    print(f"İki araçta da doğru {paired['n']} görev: medyan {paired['median_saved_s']} sn, ortalama {paired['mean_saved_s']} sn kazanç")
    print("İlk kullanılan araca göre medyan kazanç:", result["by_first_tool"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
