"""Controller - runs steps 2-7 and owns the single repair attempt.

Owner: Muhammed Said Tosun

Flow (docs/architecture.md, "Sorgu akışı"):
  link -> (ambiguity? return clarify) -> prompt -> model
  -> kind clarify/unsupported? return it
  -> validate -> run -> present
  On a repairable SqlError at validate or run: one repair call, same checks.
  A second failure, a policy rejection, a timeout or a model outage -> status "error".

`method` selects the evaluated configuration:
  "B" direct LLM, "C" LLM + glossary, "D" C + repair (local), "E" D on Gemini.
Method A (templates) lives in eval/templates.py and does not use this function.
The backend comes from settings.backend (eval/run.py sets "gemini" for E);
tests pass `backend` directly.
"""

from __future__ import annotations

from contextlib import closing
from functools import lru_cache
from time import perf_counter

from rowsetta import present
from rowsetta.linking import link, load_glossary
from rowsetta.model import ModelBackend, make_backend
from rowsetta.prompts import build_messages, build_repair_messages
from rowsetta.settings import Settings
from rowsetta.sql import connect_readonly, run_query
from rowsetta.types import Answer, LinkedQuestion, QueryResult, SqlError

METHODS = ("B", "C", "D", "E")
CLARIFY_METRIC = "Satılan adede göre mi, net satış tutarına göre mi bakayım?"
CLARIFY_PERIOD = (
    "Hangi dönemi kastediyorsunuz? Veri Aralık 2010 ile Aralık 2011 arasını kapsıyor; lütfen yıl ya da tarih belirtin."
)
EMPTY_MESSAGE = "Bu filtrelerle kayıt bulunamadı."


def _clarification(linked: LinkedQuestion) -> str:
    parts = []
    if "metric" in linked.ambiguities:
        parts.append(CLARIFY_METRIC)
    if "period" in linked.ambiguities:
        parts.append(CLARIFY_PERIOD)
    return " ".join(parts)


@lru_cache(maxsize=4)
def backend_for(settings: Settings) -> ModelBackend:
    """One backend per settings, so a rate-limited backend (Gemini free tier) spaces calls across questions."""
    return make_backend(settings)


def _chart(result: QueryResult):
    try:
        return present.choose_chart(result)
    except NotImplementedError:  # until present.py is written (task 5), answer without a chart
        return None


def answer(
    question: str, settings: Settings, *, method: str = "D", backend: ModelBackend | None = None,
    choices: dict | None = None,
) -> Answer:
    """Answer one question. `choices` holds the user's answers to a clarification:
    {"metric": "sold_qty"} and/or {"year": 2011}, as offered in Answer.options."""
    if method not in METHODS:
        raise ValueError(f"Unknown method {method!r}; method A is eval/templates.py.")
    started = perf_counter()
    timings = {"model": 0.0, "sql": 0.0}

    def finish(**fields) -> Answer:
        timings["total"] = (perf_counter() - started) * 1000
        return Answer(question=question, timings_ms=timings, **fields)

    use_glossary = method != "B"
    if use_glossary:
        choices = choices or {}
        linked = link(question, load_glossary(settings.glossary_path), metric=choices.get("metric"), year=choices.get("year"))
    else:
        linked = LinkedQuestion(text=question)
    timings["linking"] = (perf_counter() - started) * 1000
    if linked.ambiguities:
        return finish(status="clarify", message=_clarification(linked), options=linked.options)
    if linked.unsupported:
        missing = " ve ".join(linked.unsupported)
        return finish(status="unsupported", message=f"Bu soruyu yanıtlamak için gereken {missing} bilgisi veride yok.")

    backend = backend or backend_for(settings)
    calls = []
    messages = build_messages(linked, use_glossary=use_glossary)
    sql, params = None, {}
    for attempt in (1, 2):
        model_started = perf_counter()
        try:
            response, call = backend.generate(messages)
        except Exception as error:  # model outage or unusable output: no repair
            timings["model"] += (perf_counter() - model_started) * 1000
            return finish(
                status="error", sql=sql, params=params, attempts=attempt, model_calls=calls,
                message=f"Model yanıt vermedi ya da geçersiz yanıt verdi ({type(error).__name__}: {error}).",
            )
        timings["model"] += (perf_counter() - model_started) * 1000
        calls.append(call)
        if response.kind != "query":
            return finish(status=response.kind, message=response.message, attempts=attempt, model_calls=calls)

        sql, params = response.sql, response.params
        try:
            with closing(connect_readonly(settings.db_path)) as conn:
                result = run_query(sql, params, conn, timeout_s=settings.sql_timeout_s, max_rows=settings.max_rows)
        except SqlError as error:
            can_repair = method in ("D", "E") and attempt == 1 and error.repairable
            if not can_repair:
                prefix = "Sorgu düzeltmeden sonra da çalışmadı" if attempt == 2 else "Sorgu çalıştırılamadı"
                return finish(
                    status="error", sql=sql, params=params, attempts=attempt, model_calls=calls,
                    message=f"{prefix} ({error.kind}): {error.message}",
                )
            messages = build_repair_messages(linked, sql, error.message)
            continue

        timings["sql"] += result.elapsed_ms
        # SUM over no rows returns one NULL row; that is "no data", not a value to chart.
        has_values = any(value is not None for row in result.rows for value in row)
        return finish(
            status="ok" if has_values else "empty", sql=sql, params=params,
            columns=result.columns, rows=result.rows, truncated=result.truncated,
            chart=_chart(result) if has_values else None,
            message=None if has_values else EMPTY_MESSAGE,
            attempts=attempt, model_calls=calls,
        )
    raise AssertionError("unreachable: the second attempt always returns")
