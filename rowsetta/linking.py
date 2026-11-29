"""Step 2 - Turkish term and value linking (schema linking).

Owner: Duygu Özbek (written with Muhammed Said Tosun on 28 November)

Maps a Turkish question onto the schema with config/glossary_tr.json:
metric synonyms, Turkish country names -> stored values (Fransa -> France,
İrlanda -> EIRE), Turkish month names and suffixes ("Mayıs'ta") -> half-open
date ranges on the dataset timeline (Dec 2010 - Dec 2011; every month except
December exists only in 2011, so only December needs a year).

The pipeline answers without calling the model when `ambiguities` is not empty
(ask a clarification) or `unsupported` names missing data (say what is missing).

Period rules: "9 Aralık 2011" is that day; "Mayıs 2011" the month; "2011" the
year; "ilk çeyrek" a quarter; "son 3 ay" the last three calendar months of the
data, including the final (partial) month. A month or quarter without a year is
placed on the timeline; when two years fit (December, the fourth quarter) or the
question uses a relative period ("geçen yıl"), the period is ambiguous.
Two or more months of one year give their span only when they are consecutive.
"""

from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from rowsetta.types import LinkedQuestion

# Turkish case and possessive endings after folding (ı -> i, ü -> u, ş -> s ...).
SUFFIXES = (
    "i u a e in un ini unu inin unun ine una inde unda inden undan indeki undaki "
    "si su sini sunu sinin sunun sine suna sinde sunda sinden sundan "
    "nin nun ni nu na ne nda nde ndan nden ndaki ndeki ya ye yi yu yla yle "
    "da de ta te daki deki taki teki dan den tan ten la le li lu lik luk ligi lugu "
    "lar ler lari leri larin lerin lara lere larinin lerinin larini lerini larina lerine larinda lerinde lardan lerden"
).split()
SUFFIX = "(?:" + "|".join(sorted(SUFFIXES, key=len, reverse=True)) + ")"
# A final k, p or t softens before a vowel: stok -> stoğu, adet -> adedi, çeyrek -> çeyreği.
SOFTENING = {"k": "g", "p": "b", "t": "d"}

YEAR = re.compile(rf"(?<!\w)((?:19|20)[0-9]{{2}})(?:'?{SUFFIX})?(?!\w)")
LAST_MONTHS = re.compile(rf"(?<!\w)son ([0-9]{{1,2}}|bir|iki|uc|dort|bes|alti) ay(?:'?{SUFFIX})?(?!\w)")
NUMBER_WORDS = {"bir": 1, "iki": 2, "uc": 3, "dort": 4, "bes": 5, "alti": 6}
STOCK_CODE = re.compile(
    rf"(?<!\w)(?:(?:stok|urun) kodu ([a-z0-9][a-z0-9_-]*)|([0-9]{{5}}[a-z]*))(?:'?{SUFFIX})?(?!\w)"
)


def load_glossary(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize(text: str) -> str:
    """Fold case and Turkish letters so "İRLANDA'nın" and "irlanda'nin" compare equal."""
    folded = unicodedata.normalize("NFKD", text.casefold().replace("ı", "i").replace("’", "'"))
    return " ".join("".join(char for char in folded if not unicodedata.combining(char)).split())


class _Terms:
    """Find glossary terms with their Turkish endings, in order of appearance."""

    def __init__(self, aliases: dict[str, object]):
        self.values: dict[str, object] = {}
        self.softened: set[str] = set()
        for term, value in aliases.items():
            stem = normalize(term)
            self.values[stem] = value
            if stem[-1:] in SOFTENING:
                soft = stem[:-1] + SOFTENING[stem[-1]]
                self.values.setdefault(soft, value)
                self.softened.add(soft)
        self.alternation = "|".join(re.escape(stem) for stem in sorted(self.values, key=len, reverse=True))
        self.pattern = re.compile(rf"(?<!\w)({self.alternation})('?{SUFFIX})?(?!\w)") if self.values else None

    def find(self, text: str) -> tuple[str, list[object]]:
        """Return the text with matches blanked out and the matched values."""
        if self.pattern is None:
            return text, []
        found = []

        def take(match: re.Match[str]) -> str:
            stem, suffix = match.group(1), match.group(2) or ""
            if stem in self.softened and not suffix.lstrip("'")[:1] in "aeiou":
                return match.group(0)  # "stog" alone is not a word
            found.append(self.values[stem])
            return " "

        return self.pattern.sub(take, text), found


def _unique(values: list) -> list:
    return list(dict.fromkeys(values))


def _month_range(year: int, month: int, months: int = 1) -> tuple[datetime, datetime]:
    end_index = year * 12 + month - 1 + months
    return datetime(year, month, 1), datetime(end_index // 12, end_index % 12 + 1, 1)


def _years_on_timeline(month: int, months: int, first: datetime, last: datetime) -> list[int]:
    return [
        year for year in range(first.year, last.year + 1)
        if _month_range(year, month, months)[0] < last and _month_range(year, month, months)[1] > first
    ]


def _format(period: tuple[datetime, datetime]) -> tuple[str, str]:
    return period[0].isoformat(sep=" "), period[1].isoformat(sep=" ")


def _period(
    text: str, glossary: dict, chosen_year: int | None = None
) -> tuple[tuple[str, str] | None, bool, list[int]]:
    """Return ([start, end) or None, ambiguous, the years a user could choose)."""
    first, last = map(datetime.fromisoformat, glossary["dataset_range"])
    text, relative = _Terms({term: True for term in glossary.get("relative_periods", [])}).find(text)
    if relative:
        return None, True, []  # "geçen yıl" has no year to offer: the user rewrites the question

    last_months = LAST_MONTHS.search(text)
    if last_months:
        count = NUMBER_WORDS.get(last_months.group(1)) or int(last_months.group(1))
        final_month = datetime.fromordinal(last.toordinal() - 1)  # the range end is exclusive
        index = final_month.year * 12 + final_month.month - count
        return _format(_month_range(index // 12, index % 12 + 1, count)), False, []

    written_years = _unique(int(year) for year in YEAR.findall(text))
    # A chosen year only places a month or quarter; a year written in the question wins.
    years = written_years or ([chosen_year] if chosen_year is not None else [])
    text = YEAR.sub(" ", text)
    text, quarters = _Terms(glossary.get("quarters", {})).find(text)
    month_terms = _Terms(glossary["months"])
    # A day number directly before a month name: "9 Aralık".
    days = [int(day) for day in re.findall(rf"(?<!\w)([0-9]{{1,2}}) (?=(?:{month_terms.alternation})(?:\W|$))", text)]
    _, months = month_terms.find(text)
    months = _unique(months)
    if len(years) > 1 and (months or quarters):
        return None, False, []

    def place(month: int, count: int) -> tuple[int | None, list[int]]:
        """The year for a month or quarter, or None and the years it could be."""
        if years:
            return years[0], []
        candidates = _years_on_timeline(month, count, first, last)
        return (candidates[0], []) if len(candidates) == 1 else (None, candidates)

    if quarters:
        quarter = quarters[0]
        year, candidates = place(3 * quarter - 2, 3)
        return (None, True, candidates) if year is None else (_format(_month_range(year, 3 * quarter - 2, 3)), False, [])

    if months:
        placed = [place(month, 1) for month in months]
        if any(year is None for year, _ in placed):
            return None, True, sorted({year for _, candidates in placed for year in candidates})
        if len({year for year, _ in placed}) != 1:
            return None, False, []
        year = placed[0][0]
        day = days[0] if len(days) == 1 else None
        if len(months) == 1 and day:
            try:
                start = datetime(year, months[0], day)
            except ValueError:
                return _format(_month_range(year, months[0])), False, []
            return _format((start, datetime.fromordinal(start.toordinal() + 1))), False, []
        ordered = sorted(months)
        if ordered != list(range(ordered[0], ordered[0] + len(ordered))):
            return None, False, []  # e.g. "Ocak ve Mart": the model writes the filter
        return _format(_month_range(year, ordered[0], len(ordered))), False, []

    if written_years:
        ordered = sorted(written_years)
        if ordered != list(range(ordered[0], ordered[0] + len(ordered))):
            return None, False, []
        return _format((datetime(ordered[0], 1, 1), datetime(ordered[-1] + 1, 1, 1))), False, []
    return None, False, []


def link(question: str, glossary: dict, *, metric: str | None = None, year: int | None = None) -> LinkedQuestion:
    """Return the metric, countries, period and ambiguities found in `question`.

    `metric` and `year` are the user's answers to a clarification; they settle the
    matching ambiguity (a year written in the question still wins).
    """
    text = normalize(question)

    hints = []

    def take_code(match: re.Match[str]) -> str:
        hints.append((match.group(1) or match.group(2)).upper())
        return " "

    # Stock codes first, so "stok kodu" is not read as a question about stock levels.
    text = STOCK_CODE.sub(take_code, text)

    text, unsupported = _Terms(glossary.get("unsupported_topics", {})).find(text)
    text, ambiguous_terms = _Terms(glossary.get("ambiguous_terms", {})).find(text)
    metric_aliases = {term: metric for metric, terms in glossary["metrics"].items() for term in terms}
    text, metrics = _Terms(metric_aliases).find(text)
    countries = glossary["countries"]
    text, matched_countries = _Terms({**{value: value for value in countries.values()}, **countries}).find(text)
    period, period_ambiguous, years = _period(text, glossary, year)

    metrics = [metric] if metric else _unique(metrics)
    ambiguities, options = [], {}
    if not metrics and ambiguous_terms:
        ambiguities.append("metric")
        options["metric"] = _unique(choice for choices in ambiguous_terms for choice in choices)
    if period_ambiguous:
        ambiguities.append("period")
        if years:
            options["year"] = years
    return LinkedQuestion(
        text=question,
        metric=metrics[0] if len(metrics) == 1 else None,
        countries=_unique(matched_countries),
        period=period,
        product_hints=_unique(hints),
        ambiguities=ambiguities,
        unsupported=_unique(unsupported),
        options=options,
    )
