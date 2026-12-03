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
from rowsetta.types import Answer, QueryResult

load_dotenv()
settings = Settings.from_env()
if settings.backend == "ollama":
    # Allow a cold CPU load, then apply the read timeout between streamed chunks.
    settings = replace(settings, model_timeout_s=120.0, ollama_stream=True)
OPTION_LABELS = {
    "net_sales": "Net satış tutarı", "gross_sales": "Brüt satış", "credit": "İade tutarı",
    "sold_qty": "Satılan adet", "invoice_count": "Fatura sayısı",
}
EXAMPLE_QUESTIONS = (
    "Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır",
    "2011 yılının aylık net satışlarını göster",
    "2011 yılında İrlanda'ya kaç fatura kesildi?",
)
COLUMN_LABELS = {
    **OPTION_LABELS,
    "country": "Ülke",
    "month": "Ay",
    "day": "Gün",
    "product_name": "Ürün",
    "stock_code": "Ürün kodu",
}
CHART_ACCENT = "#6bd7b0"


def column_title(label: str) -> str:
    name = label.removesuffix(" (GBP)")
    title = COLUMN_LABELS.get(name, name.replace("_", " "))
    return f"{title} (GBP)" if name != label else title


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
    if kind == "bar":  # Keep long names readable and retain the SQL order.
        chart = alt.Chart(frame).mark_bar(color=CHART_ACCENT, cornerRadiusEnd=5).encode(
            x=alt.X(y, type="quantitative", title=column_title(y)),
            y=alt.Y(x, type="nominal", sort=None, title=column_title(x)),
            tooltip=[
                alt.Tooltip(x, type="nominal", title=column_title(x)),
                alt.Tooltip(y, type="quantitative", title=column_title(y)),
            ],
        ).properties(height=alt.Step(32))
    else:
        encoding = {
            "x": alt.X(x, type="ordinal", title=column_title(x)),
            "y": alt.Y(y, type="quantitative", title=column_title(y)),
        }
        if colour:
            encoding["color"] = alt.Color(colour, type="nominal", title=column_title(colour))
        chart = alt.Chart(frame).mark_line(point=True, color=CHART_ACCENT).encode(**encoding)
    st.altair_chart(chart)


def submit_question(question: str | None = None) -> None:
    # Callbacks run before widgets are rendered, so example clicks can clear the draft too.
    if question is None:
        question = st.session_state.get("question_input", "")
    question = question.strip()
    if not question:
        return
    st.session_state["question_input"] = ""
    st.session_state["question_history"].append(question)
    st.session_state["question"] = question
    st.session_state["choices"] = {}
    st.session_state["answer_pending"] = True
    st.session_state.pop("answer", None)


def choose(kind: str, value: str | int) -> None:
    st.session_state["choices"] = {**st.session_state.get("choices", {}), kind: value}
    st.session_state["answer_pending"] = True


def show_answer(result: Answer) -> None:
    if result.message:
        if result.status == "error":
            st.error(result.message)
        else:
            st.info(result.message)
    for kind, values in result.options.items():
        for column, value in zip(st.columns(len(values)), values):
            column.button(
                OPTION_LABELS.get(value, str(value)),
                key=f"choice-{kind}-{value}",
                on_click=choose,
                args=(kind, value),
            )
    if result.columns:
        labels, rows = to_display_rows(QueryResult(result.columns, result.rows, result.truncated, 0.0))
        if result.chart == "value" and rows:
            names = [str(value) for value in rows[0] if value is not None and not is_number(value)]
            for label, value in zip(labels, rows[0]):
                if is_number(value):
                    st.metric(" · ".join([column_title(label), *names]), formatted(label, value))
        elif result.chart in ("bar", "line"):
            draw_chart(result.chart, labels, rows)
        # A DataFrame keeps the column headers when there are no rows.
        st.dataframe(
            pd.DataFrame(rows, columns=labels),
            hide_index=True,
            column_config={label: column_title(label) for label in labels},
        )
        if result.truncated:
            st.caption(f"İlk {settings.max_rows} satır gösteriliyor.")
    if result.sql or result.timings_ms:
        with st.expander("SQL ve teknik ayrıntılar"):
            if result.sql:
                st.code(result.sql, language="sql")
                if result.params:
                    st.json(result.params)
            if result.timings_ms:
                st.caption(" · ".join(f"{key} {value:.0f} ms" for key, value in result.timings_ms.items()))


st.set_page_config(page_title="Rowsetta", layout="wide")
st.markdown(
    """
    <style>
    .stMainBlockContainer { max-width: 75rem; padding: 3.25rem 2rem 3rem; }
    .rowsetta-hero {
        background: #143b31;
        border: 1px solid #2b594b;
        color: #f5faf6;
        border-radius: 1.1rem;
        margin-bottom: 1.25rem;
        padding: clamp(1.4rem, 4vw, 2.35rem);
    }
    .rowsetta-hero h1 {
        color: inherit;
        font-size: clamp(2.6rem, 6vw, 4.3rem);
        letter-spacing: -.045em;
        line-height: 1.05;
        margin: 0;
        padding: 0;
    }
    .rowsetta-hero p { margin: .7rem 0 0; font-size: 1.05rem; }
    .rowsetta-hero .rowsetta-dataset { color: #b9ddd2; font-size: .9rem; }
    [data-testid="stForm"], .st-key-examples, .st-key-history, .st-key-result {
        background: #18251f;
        border-radius: .85rem;
    }
    .st-key-examples [data-testid="stElementContainer"],
    .st-key-examples [data-testid="stButton"],
    .st-key-examples button { width: 100%; }
    .st-key-examples button { justify-content: flex-start; text-align: left; }
    [data-testid="stCaptionContainer"] { opacity: 1; }
    [data-testid="stCaptionContainer"] p { color: #a5bdb0; }
    [data-testid="stFormSubmitButton"] button { color: #10271e; min-width: 4rem; }
    .st-key-history [data-testid="stText"], .st-key-result [data-testid="stText"] {
        font-family: inherit;
        white-space: pre-wrap;
        overflow-wrap: anywhere;
    }
    @media (max-width: 700px) {
        .stMainBlockContainer { padding: 2.5rem 1rem 2rem; }
    }
    </style>
    <header class="rowsetta-hero">
        <h1>Rowsetta</h1>
        <p>Perakende satışlarını Türkçe sorularla incele.</p>
        <p class="rowsetta-dataset">UCI Online Retail · Aralık 2010 – Aralık 2011 · GBP</p>
    </header>
    """,
    unsafe_allow_html=True,
)

# Keep the current question if this session was open before history was added.
previous_question = st.session_state.get("question")
st.session_state.setdefault("question_history", [previous_question] if previous_question else [])

question_panel, guide_panel = st.columns([2.2, 1], gap="medium")
with question_panel:
    with st.form("question_form", clear_on_submit=True, enter_to_submit=True):
        st.subheader("Satış sorusu")
        entry_column, submit_column = st.columns([5, 1], gap="small")
        entry_column.text_input(
            "Satış sorusu",
            key="question_input",
            label_visibility="collapsed",
            placeholder="Örn. 2011 yılının aylık net satışlarını göster",
        )
        submit_column.form_submit_button("Sor", type="primary", on_click=submit_question)
        st.caption("Soru kutusunda Enter’a basarak da gönderebilirsin.")
    result_panel = st.container()

with guide_panel:
    with st.container(border=True, key="examples"):
        st.subheader("Örnek sorular")
        for index, example in enumerate(EXAMPLE_QUESTIONS):
            st.button(example, key=f"example-{index}", on_click=submit_question, args=(example,))
    with st.container(border=True, key="history"):
        st.subheader("Soru geçmişi")
        history = st.session_state["question_history"]
        if history:
            for question in reversed(history):
                st.text(question)
        else:
            st.caption("Gönderdiğin sorular burada görünür.")

# Render the cleared form and history before making the model call.
if current_question := st.session_state.get("question"):
    with result_panel, st.container(border=True, key="result"):
        st.subheader("Sonuç")
        st.text(current_question)
        answer_area = st.empty()
        if st.session_state.pop("answer_pending", False):
            choices = st.session_state["choices"]
            answer_options = {"choices": choices} if choices else {}
            with answer_area.container(), st.spinner("Soru yanıtlanıyor…"):
                try:
                    st.session_state["answer"] = answer(current_question, settings, **answer_options)
                except NotImplementedError as exc:
                    st.session_state["answer"] = Answer("error", current_question, message=f"Henüz yazılmadı: {exc}")
        result = st.session_state.get("answer")
        if result is not None:
            with answer_area.container():
                show_answer(result)
