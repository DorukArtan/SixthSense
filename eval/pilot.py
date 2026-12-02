"""Day-1 model pilot: the development questions on each candidate model.

Owner: Muhammed Said Tosun
Usage:
  python eval/pilot.py --ollama qwen2.5-coder:7b-instruct-q4_K_M qwen3:8b --gemini gemini-flash-latest

Every model gets the same zero-shot prompt (schema, metric definitions, stored
country values) and one attempt per question, with no repair. The SQL runs on
the read-only snapshot and is scored like eval/run.py. Run it on the demo
computer so the latencies are the ones the demo will see (docs/architecture.md,
"1. gün model denemesi"). Writes eval/results/pilot_<timestamp>.csv.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from contextlib import closing
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent.parent
if not __package__:
    sys.path.insert(0, str(ROOT))

from eval import run
from rowsetta.model import GeminiBackend, ModelBackend, ModelOutputError, OllamaBackend
from rowsetta.settings import Settings
from rowsetta.sql import connect_readonly, run_query
from rowsetta.types import SqlError

DEV_QUESTIONS = ROOT / "eval" / "dev_questions.jsonl"
RESULTS_DIR = ROOT / "eval" / "results"
SCHEMA_SQL = ROOT / "db" / "schema.sql"
PILOT_COLUMNS = (
    "id", "backend", "model", "category", "expected_kind", "status", "correct",
    "model_ms", "input_tokens", "output_tokens", "sql", "params", "message",
)

SYSTEM_PROMPT = """You write one SQLite query that answers a Turkish sales question about the UCI Online Retail data (a UK online retailer, amounts in GBP).

Schema:
{schema}

Answer with JSON: kind, sql, params, metric, message.
- kind "query": sql is one SELECT (or WITH ... SELECT) that reads only sales and products. Put every literal value in params and refer to it as :name in the SQL.
- Dates: invoice_at is text 'YYYY-MM-DD HH:MM:SS'. Use half-open ranges, invoice_at >= :start AND invoice_at < :end. The data runs from {first} to {last}; every month except December exists only in 2011.
- Money columns end in _u and hold integer units (1 GBP = 10,000). Return integer sums such as SUM(net_u); never convert to GBP.
- Metrics: net_sales = SUM(net_u); gross_sales = SUM(gross_u); credit (returns and cancellations) = SUM(credit_u); sold_qty = SUM(sold_qty); invoice_count = COUNT(DISTINCT CASE WHEN net_qty > 0 THEN invoice_no END). Set metric to the one you use.
- Product questions join products ON sales.stock_code = products.stock_code, keep products.is_product = 1 and return stock_code, product_name and the metric.
- Months are SUBSTR(invoice_at, 1, 7) AS month. Order rankings by the metric, highest first, and break ties by the name or code.
- Countries are stored in English: {countries}.
- kind "clarify": the metric or the period is ambiguous, for example "en çok satan" or "en iyi" without saying quantity or amount. Ask one short Turkish question in message; sql is null.
- kind "unsupported": the data has no such information (purchase cost, profit, margin, stock levels, customers). Name the missing data in one Turkish sentence in message; sql is null."""


def pilot_messages(question: str, settings: Settings) -> list[dict]:
    with closing(connect_readonly(settings.db_path)) as db:
        countries = [country for (country,) in db.execute("SELECT DISTINCT country FROM sales ORDER BY country")]
        first, last = db.execute("SELECT MIN(invoice_at), MAX(invoice_at) FROM sales").fetchone()
    system = SYSTEM_PROMPT.format(
        schema=SCHEMA_SQL.read_text(encoding="utf-8").strip(), first=first, last=last, countries=", ".join(countries),
    )
    return [{"role": "system", "content": system}, {"role": "user", "content": question}]


def _score(question: run.Question, backend: ModelBackend, gold, settings: Settings) -> dict:
    row = {
        "id": question.id, "backend": backend.name, "model": backend.model, "category": question.category,
        "expected_kind": question.expected_kind, "status": "error", "correct": 0, "model_ms": None,
        "input_tokens": None, "output_tokens": None, "sql": None, "params": None, "message": None,
    }
    try:
        response, call = backend.generate(pilot_messages(question.text, settings))
    except ModelOutputError as error:
        return {**row, "status": "invalid_output", "message": str(error)}
    except Exception as error:  # a model outage on one question must not end the pilot
        return {**row, "message": f"{type(error).__name__}: {error}"}

    row.update(
        model_ms=call.latency_ms, input_tokens=call.input_tokens, output_tokens=call.output_tokens,
        sql=response.sql, params=json.dumps(response.params, ensure_ascii=False, sort_keys=True), message=response.message,
    )
    if response.kind != "query":
        return {**row, "status": response.kind, "correct": int(response.kind == question.expected_kind)}
    try:
        with closing(connect_readonly(settings.db_path)) as db:
            result = run_query(response.sql, response.params, db, timeout_s=settings.sql_timeout_s, max_rows=settings.max_rows)
    except SqlError as error:
        return {**row, "status": error.kind, "message": error.message}
    matches = (
        question.expected_kind == "query" and not result.truncated
        and run._rows_match([tuple(r) for r in result.rows], gold.rows, question.ordered)
    )
    return {**row, "status": "ok" if result.rows else "empty", "correct": int(matches)}


def run_pilot(questions: list[run.Question], backends: list[ModelBackend], settings: Settings) -> list[dict]:
    references = run._reference_results(questions, settings)
    return [
        _score(question, backend, references.get(question.id), settings)
        for backend in backends
        for question in questions
    ]


def summarize(rows: list[dict]) -> list[dict]:
    summary = []
    for model in dict.fromkeys(row["model"] for row in rows):
        mine = [row for row in rows if row["model"] == model]
        queries = [row for row in mine if row["expected_kind"] == "query"]
        behaviour = [row for row in mine if row["expected_kind"] != "query"]
        latencies = [row["model_ms"] for row in mine if row["model_ms"] is not None]
        summary.append({
            "model": model,
            "questions": len(mine),
            "correct": sum(row["correct"] for row in mine),
            "query_correct": f"{sum(row['correct'] for row in queries)}/{len(queries)}",
            "behaviour_correct": f"{sum(row['correct'] for row in behaviour)}/{len(behaviour)}",
            "median_model_ms": median(latencies) if latencies else None,
        })
    return summary


def make_backends(settings: Settings, ollama: list[str], gemini: list[str]) -> list[ModelBackend]:
    return [OllamaBackend(replace(settings, ollama_model=model)) for model in ollama] + [
        GeminiBackend(replace(settings, gemini_model=model)) for model in gemini
    ]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the development questions on candidate models.")
    parser.add_argument("--questions", type=Path, default=DEV_QUESTIONS)
    parser.add_argument("--ollama", nargs="*", default=[], metavar="MODEL", help="Ollama model tags")
    parser.add_argument("--gemini", nargs="*", default=[], metavar="MODEL", help="Gemini model ids (needs GEMINI_API_KEY)")
    args = parser.parse_args(argv)
    if not args.ollama and not args.gemini:
        parser.error("name at least one model with --ollama or --gemini.")

    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    settings = Settings.from_env()
    try:
        questions, _ = run.load_questions(args.questions)
        rows = run_pilot(questions, make_backends(settings, args.ollama, args.gemini), settings)
    except (run.EvaluationError, RuntimeError, OSError) as error:
        print(f"Pilot failed. {error}", file=sys.stderr)
        return 1

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    output = RESULTS_DIR / f"pilot_{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}.csv"
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=PILOT_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)

    for line in summarize(rows):
        latency = "-" if line["median_model_ms"] is None else f"{line['median_model_ms']:.0f} ms"
        print(f"{line['model']}: queries {line['query_correct']}, clarify/unsupported {line['behaviour_correct']}, median {latency}")
    print(f"Wrote {len(rows)} rows to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
