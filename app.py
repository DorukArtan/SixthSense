"""Rowsetta Streamlit app - steps 1 and 8 (question in, answer screen out).

Owner: Nilsu Kına
Run: streamlit run app.py
"""

from __future__ import annotations

from dataclasses import replace
from decimal import Decimal

import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from rowsetta.pipeline import answer
from rowsetta.present import chart_axes, to_display_rows
from rowsetta.settings import Settings
from rowsetta.types import QueryResult

load_dotenv()
settings = Settings.from_env()
if settings.backend == "ollama":
    # Allow a cold CPU load, then apply the read timeout between streamed chunks.
    settings = replace(settings, model_timeout_s=120.0, ollama_stream=True)
OPTION_LABELS = {
    "net_sales": "Net satış tutarı", "gross_sales": "Brüt satış", "credit": "İade tutarı",
    "sold_qty": "Satılan adet", "invoice_count": "Fatura sayısı",
}


def is_number(value: object) -> bool:
    return isinstance(value, (int, float, Decimal)) and not isinstance(value, bool)


def formatted(label: str, value: object) -> str:
    if label.endswith("(GBP)"):
        return f"£{value:,.2f}"
    return f"{value:,}" if isinstance(value, int) else f"{value:,.2f}"


def draw_chart(kind: str, labels: list[str], rows: list[tuple]) -> None:
    x, y, colour = chart_axes(labels, rows)
    if x is None or y is None:
        return
    frame = pd.DataFrame([[float(v) if isinstance(v, Decimal) else v for v in row] for row in rows], columns=labels)
    if kind == "bar":  # horizontal bars keep long product names readable; sort=None keeps the SQL order
        chart = alt.Chart(frame).mark_bar().encode(y=alt.Y(x, type="nominal", sort=None), x=alt.X(y, type="quantitative"))
    else:
        encoding = {"x": alt.X(x, type="ordinal"), "y": alt.Y(y, type="quantitative")}
        if colour:
            encoding["color"] = alt.Color(colour, type="nominal")
        chart = alt.Chart(frame).mark_line(point=True).encode(**encoding)
    st.altair_chart(chart)

st.set_page_config(page_title="Rowsetta", layout="wide")
st.title("Rowsetta")
st.caption("Türkçe soru → doğrulanmış SQL → tablo ve grafik · UCI Online Retail (GBP)")

# Streamlit reruns this script on every interaction, so the model is called only when
# the form is submitted and the answer is kept in session state between reruns.
with st.form("question_form"):
    question = st.text_input("Sorunuz", placeholder="Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır")
    submitted = st.form_submit_button("Sor")

if submitted and question.strip():
    st.session_state.pop("answer", None)
    st.session_state["question"], st.session_state["choices"] = question, {}
    try:
        st.session_state["answer"] = answer(question, settings)
    except NotImplementedError as exc:
        st.warning(f"Henüz yazılmadı: {exc}")
        st.stop()


def choose(kind: str, value) -> None:
    """Button callback: answer the same question again with the choices made so far."""
    choices = {**st.session_state.get("choices", {}), kind: value}
    st.session_state["choices"] = choices
    st.session_state["answer"] = answer(st.session_state["question"], settings, choices=choices)


result = st.session_state.get("answer")
if result is not None:
    st.subheader("Durum")
    st.write(result.status)
    if result.message:
        st.info(result.message)
    for kind, values in result.options.items():
        for column, value in zip(st.columns(len(values)), values):
            column.button(OPTION_LABELS.get(value, str(value)), key=f"choice-{kind}-{value}", on_click=choose, args=(kind, value))
    if result.sql:
        st.subheader("Çalıştırılan SQL")
        st.code(result.sql, language="sql")
        st.json(result.params)
    if result.columns:
        st.subheader("Sonuç")
        labels, rows = to_display_rows(QueryResult(result.columns, result.rows, result.truncated, 0.0))
        if result.chart == "value" and rows:
            names = [str(value) for value in rows[0] if value is not None and not is_number(value)]
            for label, value in zip(labels, rows[0]):
                if is_number(value):
                    st.metric(" · ".join([label, *names]), formatted(label, value))
        elif result.chart in ("bar", "line"):
            draw_chart(result.chart, labels, rows)
        # A DataFrame keeps the column headers when there are no rows.
        st.dataframe(pd.DataFrame(rows, columns=labels))
        if result.truncated:
            st.caption(f"İlk {settings.max_rows} satır gösteriliyor.")
    if result.timings_ms:
        st.caption(" · ".join(f"{k}: {v:.0f} ms" for k, v in result.timings_ms.items()))
