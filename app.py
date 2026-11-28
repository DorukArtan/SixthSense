"""Rowsetta Streamlit app - steps 1 and 8 (question in, answer screen out).

Owner: Nilsu Kına
Run: streamlit run app.py
"""

from __future__ import annotations

import streamlit as st
from dotenv import load_dotenv

from rowsetta.pipeline import answer
from rowsetta.settings import Settings

load_dotenv()
settings = Settings.from_env()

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
    try:
        st.session_state["answer"] = answer(question, settings)
    except NotImplementedError as exc:
        st.warning(f"Henüz yazılmadı: {exc}")
        st.stop()

result = st.session_state.get("answer")
if result is not None:
    st.subheader("Durum")
    st.write(result.status)
    if result.message:
        st.info(result.message)
    if result.sql:
        st.subheader("Çalıştırılan SQL")
        st.code(result.sql, language="sql")
        st.json(result.params)
    if result.columns:
        st.subheader("Sonuç")
        st.dataframe([dict(zip(result.columns, row)) for row in result.rows])
        if result.truncated:
            st.caption(f"İlk {settings.max_rows} satır gösteriliyor.")
    # TODO(owner): chart rendering from result.chart (bar / line / value card)
    if result.timings_ms:
        st.caption(" · ".join(f"{k}: {v:.0f} ms" for k, v in result.timings_ms.items()))
