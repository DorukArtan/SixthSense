"""Step 2 - Turkish term and value linking (schema linking).

Owner: Duygu Özbek

Maps a Turkish question onto the schema with config/glossary_tr.json:
metric synonyms, Turkish country names -> stored values (Fransa -> France,
Irlanda -> EIRE), Turkish month names and suffixes ("Mayıs'ta") -> half-open
date ranges on the dataset timeline (Dec 2010 - Dec 2011; every month except
December exists only in 2011, so only December needs a year).

If the metric is ambiguous ("en çok satan" = quantity or amount?), add
"metric" to `ambiguities`; the pipeline then asks the user before calling the model.
A December without a year adds "period" to `ambiguities` for the same reason.

Matching works on folded text: lower case with Turkish rules, ı -> i and
accents removed, so "İRLANDA'DA", "irlandada" and "Irlanda'da" all match.
Terms longer than three letters also match with any suffix ("Fransa'nın",
"Mayıs'ta"); terms of three letters or fewer ("ABD", "kâr") only take a short
list of case endings so they do not match inside other words.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from rowsetta.types import LinkedQuestion

TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

# Case endings allowed after short terms (already folded: ı -> i, ş -> s ...).
SHORT_SUFFIX = (
    r"(?:'?(?:i|u|a|e|in|un|ini|unu|inin|unun|na|ne|ya|ye|yi|yu|da|de|ta|te|dan|den|tan|ten|"
    r"daki|deki|taki|teki|la|le|yla|yle|lar|ler|lari|leri|larin|lerin))?"
)
YEAR = re.compile(r"(?<!\d)(20\d\d)(?!\d)")
STOCK_CODE = re.compile(r"(?<![\w])(\d{5}[A-Za-z]{0,2})(?![A-Za-z0-9])")
QUOTED = re.compile(r"[\"“”]([^\"“”]{3,80})[\"“”]")
UPPER_RUN = re.compile(r"(?<![\w'])([A-Z0-9][A-Z0-9&.,/-]*(?:\s+[A-Z0-9][A-Z0-9&.,/-]*)+)(?![\w'])")


# --------------------------------------------------------------------------- text helpers


def fold(text: str) -> str:
    """Lower-case with Turkish rules and strip accents: 'İRLANDA’DA' -> "irlanda'da"."""
    text = text.replace("I", "ı").replace("İ", "i").replace("’", "'").replace("‘", "'")
    text = text.lower().replace("ı", "i")
    decomposed = unicodedata.normalize("NFKD", text)
    return " ".join("".join(ch for ch in decomposed if not unicodedata.combining(ch)).split())


def _term_pattern(term: str) -> str:
    folded = re.escape(fold(term))
    if len(fold(term).replace(" ", "")) <= 3:
        return rf"(?<!\w){folded}{SHORT_SUFFIX}(?!\w)"
    return rf"(?<!\w){folded}"


def find_terms(text: str, terms: dict[str, object]) -> list[tuple[int, object]]:
    """Return (position, value) for each term found in folded `text`.

    Longer terms win when two terms overlap ("brüt satış" beats "satış").
    Results are in the order they appear in the question.
    """
    candidates = []
    for term, value in terms.items():
        for match in re.finditer(_term_pattern(term), text):
            candidates.append((match.start(), match.end(), value))
    chosen: list[tuple[int, int, object]] = []
    for start, end, value in sorted(candidates, key=lambda c: -(c[1] - c[0])):
        if all(end <= s or start >= e for s, e, _ in chosen):
            chosen.append((start, end, value))
    return [(start, value) for start, _, value in sorted(chosen, key=lambda c: c[0])]


def _unique(values):
    return list(dict.fromkeys(values))


# --------------------------------------------------------------------------- glossary


def load_glossary(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _metric_terms(glossary: dict) -> dict[str, str]:
    return {term: metric for metric, terms in glossary["metrics"].items() for term in terms}


def _country_terms(glossary: dict) -> dict[str, str]:
    countries = glossary["countries"]
    # Stored English values ("France", "EIRE") are accepted as they are.
    return {**{value: value for value in countries.values()}, **countries}


# --------------------------------------------------------------------------- periods


def _month_start(year: int, month: int) -> datetime:
    return datetime(year + (month - 1) // 12, (month - 1) % 12 + 1, 1)


def _fmt(start: datetime, end: datetime) -> tuple[str, str]:
    return start.strftime(TIME_FORMAT), end.strftime(TIME_FORMAT)


def _nearest_year(position: int, years: list[tuple[int, int]], window: int = 20) -> int | None:
    best = None
    for year_pos, year in years:
        distance = abs(year_pos - position)
        if distance <= window and (best is None or distance < best[0]):
            best = (distance, year)
    return best[1] if best else None


def _relative_months(text: str, glossary: dict) -> int | None:
    """'son 3 ay', 'son üç ay', 'son ay' -> number of months, else None."""
    numbers = {fold(word): value for word, value in glossary.get("number_words", {}).items()}
    words = "|".join(re.escape(w) for w in sorted(numbers, key=len, reverse=True))
    match = re.search(rf"(?<!\w)son\s+(?:(\d{{1,2}})|({words}))?\s*ay\w*", text)
    if not match:
        return None
    if match.group(1):
        return int(match.group(1))
    if match.group(2):
        return numbers[match.group(2)]
    return 1


def find_period(text: str, glossary: dict) -> tuple[tuple[str, str] | None, bool]:
    """Return ([start, end) or None, year_is_ambiguous) for folded `text`."""
    first, last = (datetime.strptime(v, TIME_FORMAT) for v in glossary["dataset_range"])
    default_year = glossary.get("default_year", 2011)
    years = [(m.start(), int(m.group(1))) for m in YEAR.finditer(text)]

    n_months = _relative_months(text, glossary)
    if n_months:
        # `last` is exclusive; the dataset's last month is the one containing last - 1 day.
        last_month = last.month if last.day > 1 else last.month - 1
        start = _month_start(last.year, last_month - n_months + 1)
        return _fmt(max(start, first), last), False

    quarters = find_terms(text, glossary.get("quarters", {}))
    halves = find_terms(text, glossary.get("half_years", {}))
    if quarters or halves:
        spans = []
        for pos, q in quarters:
            year = _nearest_year(pos, years) or default_year
            spans.append((_month_start(year, 3 * q - 2), _month_start(year, 3 * q + 1)))
        for pos, h in halves:
            year = _nearest_year(pos, years) or default_year
            spans.append((_month_start(year, 6 * h - 5), _month_start(year, 6 * h + 1)))
        return _fmt(min(s for s, _ in spans), max(e for _, e in spans)), False

    months = find_terms(text, glossary["months"])
    if months:
        spans, ambiguous = [], False
        for pos, month in months:
            year = _nearest_year(pos, years)
            if year is None:
                if len({y for _, y in years}) == 1:
                    year = years[0][1]
                else:
                    # Only months that exist in a single data year can be resolved.
                    options = [y for y in range(first.year, last.year + 1)
                               if _month_start(y, month) < last and _month_start(y, month + 1) > first]
                    if len(options) != 1:
                        ambiguous = True
                        continue
                    year = options[0]
            spans.append((_month_start(year, month), _month_start(year, month + 1)))
        if not spans:
            return None, ambiguous
        return _fmt(min(s for s, _ in spans), max(e for _, e in spans)), ambiguous

    if years:
        values = [y for _, y in years]
        return _fmt(datetime(min(values), 1, 1), datetime(max(values) + 1, 1, 1)), False
    return None, False


# --------------------------------------------------------------------------- products


def find_product_hints(question: str, glossary: dict) -> list[str]:
    """Stock codes (85123A), quoted names and ALL-CAPS English product names."""
    hints = [code.upper() for code in STOCK_CODE.findall(question)]
    hints += [name.strip() for name in QUOTED.findall(question)]
    known = {fold(t) for t in [*_country_terms(glossary), *glossary["months"]]}
    for run in UPPER_RUN.findall(question):
        words = run.split()
        if sum(any(c.isalpha() for c in w) for w in words) >= 2 and fold(run) not in known:
            hints.append(run.strip(" ,."))
    return _unique(h for h in hints if h)


# --------------------------------------------------------------------------- main entry


def link(question: str, glossary: dict) -> LinkedQuestion:
    """Return the metric, countries, period and ambiguities found in `question`."""
    text = fold(question)
    ambiguities: list[str] = []

    explicit = [m for _, m in find_terms(text, _metric_terms(glossary))]
    fallback = [m for _, m in find_terms(text, glossary.get("fallback_metric_terms", {}))]
    ambiguous = find_terms(text, glossary.get("ambiguous_terms", {}))
    metric = None
    if explicit:
        # An explicit metric settles "en çok satan" ("en çok satan ürün, adet olarak").
        metric = explicit[0]
    elif ambiguous:
        ambiguities.append("metric")
    elif fallback:
        # Plain "satış" means sales amount.
        metric = fallback[0]

    countries = _unique(v for _, v in find_terms(text, _country_terms(glossary)))

    period, period_ambiguous = find_period(text, glossary)
    if period_ambiguous:
        ambiguities.append("period")

    return LinkedQuestion(
        text=question,
        metric=metric,
        countries=countries,
        period=period,
        product_hints=find_product_hints(question, glossary),
        ambiguities=ambiguities,
    )


def unsupported_topic(question: str, glossary: dict) -> str | None:
    """Name of the missing data when the question needs it (cost, profit, stock, customer).

    Not part of LinkedQuestion (types.py is frozen); prompts.py or pipeline.py may
    call it to answer "unsupported" without a model call.
    """
    found = find_terms(fold(question), glossary.get("unsupported_topics", {}))
    return found[0][1] if found else None
