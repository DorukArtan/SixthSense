"""Step 7 - Result presentation.

Owner: Nilsu Kına (written with Muhammed Said Tosun on 28 November)

Money columns (*_u) are integer units: 1 GBP = 10,000 units. Convert with
Decimal after aggregation and round half up to two decimals for display only.
Chart choice: category ranking -> "bar", time series -> "line",
single scalar -> "value". Keep column headers for empty results.

Time columns are recognised by their values ("2011-05", "2011-05-02"), since
the model names columns freely; a single row is always a value card.
"""

from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal

from rowsetta.types import ChartKind, QueryResult

UNITS_PER_GBP = Decimal(10_000)
TIME_VALUE = re.compile(r"[0-9]{4}-[0-9]{2}(-[0-9]{2})?")


def units_to_gbp(units: int | float | Decimal) -> Decimal:
    # str() keeps a float such as 2825000.0 exact before scaling.
    return (Decimal(str(units)) / UNITS_PER_GBP).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _is_number(value: object) -> bool:
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def _column_kinds(rows: list[tuple]) -> list[str]:
    """'number', 'time' or 'text' for each column, judged on the non-null values."""
    kinds = []
    for values in zip(*rows):
        present = [value for value in values if value is not None]
        if present and all(_is_number(value) for value in present):
            kinds.append("number")
        elif present and all(isinstance(value, str) and TIME_VALUE.fullmatch(value) for value in present):
            kinds.append("time")
        else:
            kinds.append("text")
    return kinds


def choose_chart(result: QueryResult) -> ChartKind | None:
    rows = result.rows
    if not rows or not any(value is not None for row in rows for value in row):
        return None
    kinds = _column_kinds(rows)
    if "number" not in kinds:
        return None
    if len(rows) == 1:
        return "value"
    if "time" in kinds:
        return "line"
    if "text" in kinds:
        return "bar"
    return None


def chart_axes(labels: list[str], rows: list[tuple]) -> tuple[str | None, str | None, str | None]:
    """(x, y, colour) for a bar or line chart: time first, else the last text column (a name over a code)."""
    kinds = _column_kinds(rows)
    numbers = [label for label, kind in zip(labels, kinds) if kind == "number"]
    times = [label for label, kind in zip(labels, kinds) if kind == "time"]
    texts = [label for label, kind in zip(labels, kinds) if kind == "text"]
    y = numbers[0] if numbers else None
    if times:
        return times[0], y, texts[0] if texts else None
    return (texts[-1] if texts else None), y, None


def to_display_rows(result: QueryResult) -> tuple[list[str], list[tuple]]:
    """Column labels and rows with *_u columns converted to GBP."""
    money = [column.endswith("_u") for column in result.columns]
    labels = [f"{column[:-2]} (GBP)" if is_money else column for column, is_money in zip(result.columns, money)]
    rows = [
        tuple(units_to_gbp(value) if is_money and _is_number(value) else value for value, is_money in zip(row, money))
        for row in result.rows
    ]
    return labels, rows
