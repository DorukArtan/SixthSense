from decimal import Decimal

import pytest

from rowsetta.present import chart_axes, choose_chart, to_display_rows
from rowsetta.types import QueryResult


def result(columns, rows):
    return QueryResult(columns, rows, truncated=False, elapsed_ms=0.0)


@pytest.mark.parametrize(("columns", "rows", "chart"), [
    (["country", "net_sales_u"], [("France", 1), ("Germany", 2)], "bar"),
    (["stock_code", "product_name", "sold_qty"], [("23084", "RABBIT NIGHT LIGHT", 14954), ("22197", "POPCORN HOLDER", 12460)], "bar"),
    # Time is recognised by the values, whatever the model named the column.
    (["ay", "net_sales"], [("2011-01", 1), ("2011-02", 2)], "line"),
    (["day", "credit_u"], [("2011-05-02", 0), ("2011-05-22", 31250)], "line"),
    (["month", "country", "net_sales_u"], [("2011-05", "France", 1), ("2011-05", "Germany", 2)], "line"),
    (["net_sales_u"], [(5,)], "value"),
    (["gross_sales_u", "net_sales_u"], [(2009206000, 321315300)], "value"),
    # A single row with a label is still one number to read.
    (["month", "credit_u"], [("2011-01", 1313643000)], "value"),
    (["net_sales_u"], [(None,)], None),
    (["country", "net_sales_u"], [], None),
    (["country"], [("France",), ("Germany",)], None),
])
def test_choose_chart(columns, rows, chart):
    assert choose_chart(result(columns, rows)) == chart


def test_money_columns_are_shown_in_gbp_and_other_columns_are_kept():
    labels, rows = to_display_rows(result(
        ["country", "net_sales_u", "sold_qty"],
        [("France", 175270800, 3), ("Germany", 181250, 4), ("Spain", None, 5), ("Italy", 2825000.0, 6)],
    ))
    assert labels == ["country", "net_sales (GBP)", "sold_qty"]
    assert rows == [
        ("France", Decimal("17527.08"), 3),
        ("Germany", Decimal("18.13"), 4),  # 18.125 rounds half up
        ("Spain", None, 5),
        ("Italy", Decimal("282.50"), 6),  # SQLite total() returns a float
    ]


@pytest.mark.parametrize(("labels", "rows", "axes"), [
    (["country", "net_sales (GBP)"], [("France", 1)], ("country", "net_sales (GBP)", None)),
    (["month", "country", "net_sales (GBP)"], [("2011-05", "France", 1)], ("month", "net_sales (GBP)", "country")),
    (["stock_code", "product_name", "sold_qty"], [("23084", "RABBIT NIGHT LIGHT", 1)], ("product_name", "sold_qty", None)),
])
def test_chart_axes(labels, rows, axes):
    assert chart_axes(labels, rows) == axes
