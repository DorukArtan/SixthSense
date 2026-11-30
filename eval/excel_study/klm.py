"""Excel vs Rowsetta time for the five study tasks (R7) with the Keystroke-Level Model.

Owner: Nilsu Kına (written with Muhammed Said Tosun on 30 November)
Usage: python eval/excel_study/klm.py [eval/excel_study/results/D_....csv]

Method. Excel times are computed with the Keystroke-Level Model (Card, Moran and Newell,
"The keystroke-level model for user performance time with interactive systems",
Communications of the ACM 23(7), 1980): a task is written as a sequence of operators with
published times. Rowsetta times use the same operators for typing the question and the
answer, plus the response time measured by `eval/run.py` on the demo computer.

Assumptions, chosen in Excel's favour: the workbook (data/excel_study.xlsx) and the app are
already open; the user knows pivot tables (G1-G4) and Excel 365 dynamic-array formulas (G5);
no errors, no searching for menus, country names typed in short ("neth"); pivot cache and
refresh times are short estimates for 539,391 rows. Typing the final answer costs the same
in both tools. A task Rowsetta answered wrongly gets no time credit.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent.parent
STUDY = Path(__file__).resolve().parent
RESULTS = STUDY / "results"

# Card, Moran and Newell (1980): K = average skilled typist (40 wpm).
OPERATORS = {"K": 0.28, "P": 1.10, "B": 0.10, "H": 0.40, "M": 1.35}
NAMES = {"K": "tuş", "P": "fareyle hedefe gitme", "B": "fare düğmesi", "H": "el klavye/fare", "M": "zihinsel hazırlık", "R": "sistem yanıtı"}

QUESTIONS = {
    task["id"]: task["question"]
    for task in map(json.loads, (STUDY / "tasks.jsonl").read_text(encoding="utf-8").splitlines())
}
ANSWERS = {
    "G1": "26843.09",
    "G2": "United Kingdom 7522125.80; Netherlands 275877.06; EIRE 254246.87; Germany 207135.37; France 187828.54",
    "G3": "WORLD WAR 2 GLIDERS ASSTD DESIGNS; RABBIT NIGHT LIGHT; POPCORN HOLDER",
    "G4": "9155 5301 8639 2216 9780 9441 5656 7948 12912 13737 17085 3631",
    "G5": "86",
}
G5_FORMULA = (
    '=COUNTA(UNIQUE(FILTER(Veri!A2:A539392,(Veri!C2:C539392="Spain")'
    "*(YEAR(Veri!B2:B539392)=2011)*(Veri!G2:G539392>0))))"
)


def seconds(steps: list[tuple]) -> float:
    return sum(count if op == "R" else OPERATORS[op] * count for op, count, _ in steps)


def think(note: str) -> list[tuple]:
    return [("M", 1, note)]


def click(note: str) -> list[tuple]:
    return [("P", 1, note), ("B", 2, note)]


def drag(note: str) -> list[tuple]:
    return [("P", 1, note), ("B", 1, note), ("P", 1, note), ("B", 1, note)]


def type_text(text: str, note: str = "yazma") -> list[tuple]:
    return [("H", 1, "klavyeye geç"), ("K", len(text), note), ("H", 1, "fareye dön")]


def wait(duration: float, note: str) -> list[tuple]:
    return [("R", duration, note)]


def new_pivot() -> list[tuple]:
    return (think("pivot tablo ekle") + click("Ekle sekmesi") + click("PivotTable") + wait(1.0, "iletişim kutusu")
            + think("aralığı kontrol et") + click("Tamam") + wait(3.0, "539.391 satırlık pivot önbelleği"))


def place(field: str, area: str) -> list[tuple]:
    return think(f"{field} alanını seç") + drag(f"{field} → {area}") + wait(1.0, "pivot yenileme")


def filter_to(field: str, search: str) -> list[tuple]:
    return (think(f"{field} filtresi") + click(f"{field} açılır menüsü") + type_text(search, "arama kutusu")
            + click("Tamam") + wait(1.0, "pivot yenileme"))


def sort_descending(where: str) -> list[tuple]:
    return (think("sırala") + click(f"{where} sağ tık") + click("Sırala") + click("Büyükten küçüğe")
            + wait(0.5, "sıralama"))


EXCEL_STEPS = {
    "G1": new_pivot() + place("Ülke", "Filtreler") + filter_to("Ülke", "neth") + place("Tarih", "Satırlar")
    + think("Haziran'ı bul") + click("2011'i aç") + click("2. çeyreği aç") + place("Net Tutar", "Değerler")
    + think("Haziran satırını oku") + think("cevabı yaz") + type_text(ANSWERS["G1"]),
    "G2": new_pivot() + place("Ülke", "Satırlar") + place("Tarih", "Sütunlar") + place("Net Tutar", "Değerler")
    + sort_descending("2011 sütununda bir hücreye") + think("ilk 5 satırı oku") + think("cevabı yaz")
    + type_text(ANSWERS["G2"]),
    "G3": new_pivot() + place("Gerçek Ürün (1/0)", "Filtreler") + filter_to("Gerçek Ürün (1/0)", "1")
    + place("Ürün Adı", "Satırlar") + place("Tarih", "Sütunlar") + think("Ekim'i bul") + click("2011'i aç")
    + click("4. çeyreği aç") + place("Net Adet", "Değerler") + sort_descending("Ekim sütununda bir hücreye")
    + think("ilk 3 ürünü oku") + think("cevabı yaz") + type_text(ANSWERS["G3"]),
    "G4": new_pivot() + place("Ülke", "Filtreler") + filter_to("Ülke", "fran") + place("Tarih", "Satırlar")
    + think("ayları aç") + click("2011'e sağ tık") + click("Genişlet/Daralt") + click("Tüm alanı genişlet")
    + wait(0.5, "genişletme") + place("Net Adet", "Değerler") + think("12 ayı oku") + think("cevabı yaz")
    + type_text(ANSWERS["G4"]),
    "G5": think("farklı fatura sayısı formülünü kur") + think("İspanya, 2011 ve iptal koşullarını kur")
    + think("sütun harflerini kontrol et") + click("boş hücre") + type_text(G5_FORMULA, "formül") + [("K", 1, "Enter")]
    + wait(2.0, "539.391 satırda hesap") + think("sonucu oku") + think("cevabı yaz") + type_text(ANSWERS["G5"]),
}


def rowsetta_steps(question: str, answer: str, latency_s: float) -> list[tuple]:
    return (think("soruyu kur") + click("soru kutusu") + type_text(question, "soru") + click("Sor")
            + wait(latency_s, "ölçülen yanıt süresi") + think("sonucu oku") + type_text(answer))


def compare(measured: dict[str, dict]) -> list[dict]:
    lines = []
    for task in EXCEL_STEPS:
        run = measured.get(task)
        excel = seconds(EXCEL_STEPS[task])
        rowsetta = seconds(rowsetta_steps(QUESTIONS[task], ANSWERS[task], float(run["total_ms"]) / 1000)) if run else None
        correct = bool(run) and run["correct"] == "1"
        lines.append({
            "task": task, "excel_s": excel, "rowsetta_s": rowsetta, "rowsetta_correct": correct,
            "saved_s": excel - rowsetta if correct else None,
        })
    return lines


def main(argv: list[str]) -> int:
    path = Path(argv[0]) if argv else max(RESULTS.glob("D_*.csv"), default=None)
    if path is None:
        print("No Rowsetta run found. First: python eval/run.py --method D "
              "--questions eval/excel_study/tasks.jsonl --output-dir eval/excel_study/results", file=sys.stderr)
        return 1
    with path.open(encoding="utf-8", newline="") as stream:
        measured = {row["id"]: row for row in csv.DictReader(stream)}
    lines = compare(measured)
    print(f"Rowsetta ölçümü: {path.name}\n")
    print("| Görev | Excel (KLM) sn | Rowsetta sn | Rowsetta doğru | Kazanç sn |")
    print("| --- | --- | --- | --- | --- |")
    for line in lines:
        rowsetta = "-" if line["rowsetta_s"] is None else f"{line['rowsetta_s']:.1f}"
        saved = "-" if line["saved_s"] is None else f"{line['saved_s']:.1f}"
        print(f"| {line['task']} | {line['excel_s']:.1f} | {rowsetta} | {'evet' if line['rowsetta_correct'] else 'hayır'} | {saved} |")
    credited = [line for line in lines if line["saved_s"] is not None]
    if credited:
        excel_total = sum(line["excel_s"] for line in credited)
        rowsetta_total = sum(line["rowsetta_s"] for line in credited)
        print(f"\nDoğru cevaplanan {len(credited)}/{len(lines)} görev: Excel {excel_total:.0f} sn, Rowsetta {rowsetta_total:.0f} sn, "
              f"toplam kazanç {excel_total - rowsetta_total:.0f} sn; görev başına medyan kazanç "
              f"{median(line['saved_s'] for line in credited):.1f} sn.")
    print("\nExcel adımları (operatör sayısı):")
    for task, steps in EXCEL_STEPS.items():
        counts = {op: 0 for op in ("M", "P", "B", "H", "K")}
        waits = 0.0
        for op, count, _ in steps:
            if op == "R":
                waits += count
            else:
                counts[op] += count
        print(f"  {task}: " + ", ".join(f"{op}×{n}" for op, n in counts.items()) + f", sistem {waits:.1f} sn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
