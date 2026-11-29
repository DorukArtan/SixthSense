"""Step 3 - Prompt construction.

Owner: Muhammed Said Tosun

The prompt holds: the schema summary (db/schema.sql), metric definitions,
the values linking.py matched, and 3-5 examples from eval/dev_questions.jsonl.
Never put a test question (eval/questions.jsonl) into a prompt.

Method B gets the schema and output rules only. Methods C, D and E add the
metric definitions, the linked values and the development examples; a question
that is itself an example is never shown its own answer.

Keep a PROMPT_VERSION string and bump it on every change; eval/run.py records it.
"""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from rowsetta.linking import link, load_glossary
from rowsetta.types import LinkedQuestion

PROMPT_VERSION = "1.4"  # 1.1: metric SQL; 1.2: money aliases keep _u; 1.3: sold_qty is net; 1.4: one product -> metric only

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_PATH = ROOT / "db" / "schema.sql"
GLOSSARY_PATH = ROOT / "config" / "glossary_tr.json"
EXAMPLES_PATH = ROOT / "eval" / "dev_questions.jsonl"
# Country filter, invoice count, product ranking, quarter + credit ranking.
EXAMPLE_IDS = ("D001", "D002", "D005", "D007")
METRIC_SQL = {
    "net_sales": "SUM(net_u)",
    "gross_sales": "SUM(gross_u)",
    "credit": "SUM(credit_u)",
    "sold_qty": "SUM(sold_qty)",
    "invoice_count": "COUNT(DISTINCT CASE WHEN net_qty > 0 THEN invoice_no END)",
}

RULES = """You write one SQLite query that answers a Turkish sales question about the UCI Online Retail data (a UK online retailer, amounts in GBP). The data runs from {first} to {last}.

Schema:
{schema}

Answer with JSON: kind, sql, params, metric, message.
- kind "query": sql is one SELECT (or WITH ... SELECT) that reads only sales and products. Put every literal value in params and refer to it as :name in the SQL, one parameter per value (no lists). Param names have no ':' prefix.
- Dates: invoice_at is text 'YYYY-MM-DD HH:MM:SS'. Use half-open ranges: invoice_at >= :start AND invoice_at < :end.
- Money columns end in _u and hold integer units (1 GBP = 10,000). Return integer sums such as SUM(net_u) AS net_sales_u; never convert to GBP, and keep the _u ending on every money column name so the app can show it in GBP.
- Return only the columns the question asks for.
- kind "clarify": the question is ambiguous. Ask one short Turkish question in message; sql is null.
- kind "unsupported": the data has no such information (purchase cost, profit, stock levels, customers). Name the missing data in one Turkish sentence in message; sql is null."""

DEFINITIONS = """

Metric definitions (set metric to the one you use):
- net_sales = SUM(net_u); gross_sales = SUM(gross_u); credit (returns and cancellations) = SUM(credit_u); sold_qty = SUM(sold_qty), units sold net of cancellations.
- invoice_count = COUNT(DISTINCT CASE WHEN net_qty > 0 THEN invoice_no END). Cancellation invoices are not counted.
- Questions that group or rank products join products ON sales.stock_code = products.stock_code, keep products.is_product = 1 and return stock_code, product_name and the metric. A question about one given stock code or product name returns only the metric.
- Months are SUBSTR(invoice_at, 1, 7) AS month.
- Rankings order by the metric, highest first, and break ties by name or code. "En ... ay / ülke / ürün" without a number asks for one row (LIMIT 1).
- The user message lists values linked from the question. Use them exactly as given: stored country values, and the period as :start and :end."""


def _rules(use_glossary: bool) -> str:
    glossary = load_glossary(GLOSSARY_PATH)
    first, last = glossary["dataset_range"]
    last_day = datetime.fromordinal(datetime.fromisoformat(last).toordinal() - 1).date()
    text = RULES.format(first=first[:10], last=last_day, schema=SCHEMA_PATH.read_text(encoding="utf-8").strip())
    return text + DEFINITIONS if use_glossary else text


def _question_message(linked: LinkedQuestion, use_glossary: bool) -> str:
    lines = [f"Question: {linked.text}"]
    if not use_glossary:
        return lines[0]
    hints = []
    if linked.metric:
        hints.append(f"- metric: {linked.metric} = {METRIC_SQL[linked.metric]}")
    if linked.countries:
        hints.append("- country values: " + ", ".join(f"'{country}'" for country in linked.countries))
    if linked.period:
        hints.append(f"- period: start = '{linked.period[0]}', end = '{linked.period[1]}'")
    if linked.product_hints:
        hints.append("- stock codes: " + ", ".join(f"'{code}'" for code in linked.product_hints))
    if hints:
        lines += ["Linked values:", *hints]
    return "\n".join(lines)


def _examples(question: str) -> list[dict]:
    if not EXAMPLES_PATH.exists():
        return []
    glossary = load_glossary(GLOSSARY_PATH)
    records = {}
    for line in EXAMPLES_PATH.read_text(encoding="utf-8").splitlines():
        if line.strip():
            record = json.loads(line)
            records[record["id"]] = record
    messages = []
    for example_id in EXAMPLE_IDS:
        record = records.get(example_id)
        if record is None or record["question"] == question or record.get("expected_kind") != "query":
            continue
        linked = link(record["question"], glossary)
        answer = {"kind": "query", "sql": record["gold_sql"], "params": record["gold_params"], "metric": linked.metric, "message": None}
        messages += [
            {"role": "user", "content": _question_message(linked, use_glossary=True)},
            {"role": "assistant", "content": json.dumps(answer, ensure_ascii=False)},
        ]
    return messages


def build_messages(linked: LinkedQuestion, *, use_glossary: bool = True) -> list[dict]:
    """Chat messages for the first attempt.

    use_glossary=False gives method B (question + schema only, no linking hints).
    """
    examples = _examples(linked.text) if use_glossary else []
    return [
        {"role": "system", "content": _rules(use_glossary)},
        *examples,
        {"role": "user", "content": _question_message(linked, use_glossary)},
    ]


def build_repair_messages(
    linked: LinkedQuestion, failed_sql: str, error_message: str
) -> list[dict]:
    """Chat messages for the single repair attempt after a repairable SqlError."""
    repair = (
        "The SQL for this question failed.\n"
        f"SQL:\n{failed_sql}\n"
        f"Error: {error_message}\n"
        "Return the corrected JSON for the same question."
    )
    return [*build_messages(linked), {"role": "user", "content": repair}]
