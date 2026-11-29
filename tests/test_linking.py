"""Tests for rowsetta/linking.py with the real glossary (config/glossary_tr.json)."""

from __future__ import annotations

from pathlib import Path

import pytest

from rowsetta.linking import fold, link, load_glossary, unsupported_topic

ROOT = Path(__file__).resolve().parent.parent
GLOSSARY = load_glossary(ROOT / "config" / "glossary_tr.json")


def month(start: str, end: str) -> tuple[str, str]:
    return f"{start} 00:00:00", f"{end} 00:00:00"


def test_fold_handles_turkish_letters():
    assert fold("İRLANDA’DA") == "irlanda'da"
    assert fold("IĞDIR Şubat") == "igdir subat"


def test_example_from_architecture():
    linked = link("Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır", GLOSSARY)
    assert linked.metric == "net_sales"
    assert linked.countries == ["France", "Germany"]
    assert linked.period == month("2011-05-01", "2011-06-01")
    assert linked.ambiguities == []


@pytest.mark.parametrize(
    ("question", "countries"),
    [
        ("İrlanda'da ciro ne kadar?", ["EIRE"]),
        ("IRLANDA ve Güney Afrika", ["EIRE", "RSA"]),
        ("ingilterenin cirosu", ["United Kingdom"]),
        ("ABD'de kaç fatura kesildi?", ["USA"]),
        ("Birleşik Arap Emirlikleri ve BAE", ["United Arab Emirates"]),
        ("İsveç ile İsviçre", ["Sweden", "Switzerland"]),
        ("Avustralya ve Avusturya", ["Australia", "Austria"]),
        ("France and Germany", ["France", "Germany"]),
        ("Ülke bazında ciro", []),
    ],
)
def test_countries(question, countries):
    assert link(question, GLOSSARY).countries == countries


@pytest.mark.parametrize(
    ("question", "metric"),
    [
        ("Toplam ciro nedir?", "net_sales"),
        ("Brüt satış ne kadar?", "gross_sales"),
        ("Mart ayında iade tutarı", "credit"),
        ("Kaç adet satıldı?", "sold_qty"),
        ("Fransa'da kaç sipariş var?", "invoice_count"),
        ("Fransa'da satışlar", "net_sales"),
        ("Fransa nerede?", None),
    ],
)
def test_metrics(question, metric):
    linked = link(question, GLOSSARY)
    assert linked.metric == metric
    assert "metric" not in linked.ambiguities


def test_ambiguous_metric_asks_user():
    linked = link("En çok satan ürün hangisi?", GLOSSARY)
    assert linked.metric is None
    assert linked.ambiguities == ["metric"]


def test_explicit_metric_resolves_ambiguous_term():
    linked = link("Adet olarak en çok satan ürün hangisi?", GLOSSARY)
    assert linked.metric == "sold_qty"
    assert linked.ambiguities == []


@pytest.mark.parametrize(
    ("question", "period"),
    [
        ("Mayıs'ta ciro", month("2011-05-01", "2011-06-01")),
        ("MART AYINDA ciro", month("2011-03-01", "2011-04-01")),
        ("Aralık 2010'da ciro", month("2010-12-01", "2011-01-01")),
        ("2011 yılının Aralık ayında ciro", month("2011-12-01", "2012-01-01")),
        ("Mart'tan Mayıs'a kadar ciro", month("2011-03-01", "2011-06-01")),
        ("2011'de toplam ciro", month("2011-01-01", "2012-01-01")),
        ("İlk çeyrekte ciro", month("2011-01-01", "2011-04-01")),
        ("2011 3. çeyrek ciro", month("2011-07-01", "2011-10-01")),
        ("İlk yarıda ciro", month("2011-01-01", "2011-07-01")),
        ("Son 3 ayda ciro", ("2011-10-01 00:00:00", "2011-12-10 00:00:00")),
        ("son üç ay ciro", ("2011-10-01 00:00:00", "2011-12-10 00:00:00")),
        ("Fransa'nın cirosu", None),
    ],
)
def test_periods(question, period):
    linked = link(question, GLOSSARY)
    assert linked.period == period
    assert "period" not in linked.ambiguities


def test_december_without_year_is_ambiguous():
    linked = link("Aralık'ta ciro ne kadar?", GLOSSARY)
    assert linked.period is None
    assert linked.ambiguities == ["period"]


def test_product_hints():
    linked = link('85123A kodlu ürünün ve "WHITE METAL LANTERN" ürününün adedi', GLOSSARY)
    assert linked.product_hints == ["85123A", "WHITE METAL LANTERN"]
    caps = link("JUMBO BAG RED RETROSPOT kaç adet satıldı?", GLOSSARY)
    assert caps.product_hints == ["JUMBO BAG RED RETROSPOT"]
    assert link("MAYIS'TA Fransa'nın cirosu", GLOSSARY).product_hints == []


@pytest.mark.parametrize(
    ("question", "topic"),
    [
        ("Fransa'da kâr marjı nedir?", "alış maliyeti"),
        ("Ürünlerin kârı ne kadar?", "alış maliyeti"),
        ("Stokta kaç tane kaldı?", "stok seviyesi"),
        ("En çok alışveriş yapan müşteri kim?", "müşteri kimliği (aktarılmıyor)"),
        ("Fransa ve Almanya'yı karşılaştır", None),
        ("Stok kodu 85123A olan ürünün cirosu", None),
    ],
)
def test_unsupported_topic(question, topic):
    assert unsupported_topic(question, GLOSSARY) == topic
