from pathlib import Path

import pytest

from rowsetta.linking import link, load_glossary

GLOSSARY = load_glossary(Path(__file__).resolve().parent.parent / "config" / "glossary_tr.json")
YEAR_2011 = ("2011-01-01 00:00:00", "2012-01-01 00:00:00")
# Every country value in the UCI snapshot except "Unspecified".
UCI_COUNTRIES = {
    "Australia", "Austria", "Bahrain", "Belgium", "Brazil", "Canada", "Channel Islands", "Cyprus",
    "Czech Republic", "Denmark", "EIRE", "European Community", "Finland", "France", "Germany", "Greece",
    "Hong Kong", "Iceland", "Israel", "Italy", "Japan", "Lebanon", "Lithuania", "Malta", "Netherlands",
    "Norway", "Poland", "Portugal", "RSA", "Saudi Arabia", "Singapore", "Spain", "Sweden", "Switzerland",
    "USA", "United Arab Emirates", "United Kingdom",
}


def fields(question):
    linked = link(question, GLOSSARY)
    assert linked.text == question
    return linked.metric, linked.countries, linked.period, linked.ambiguities, linked.unsupported


@pytest.mark.parametrize(("question", "expected"), [
    ("Mayıs 2011'de Fransa ve Almanya'nın net satışını karşılaştır",
     ("net_sales", ["France", "Germany"], ("2011-05-01 00:00:00", "2011-06-01 00:00:00"), [], [])),
    ("2011 yılında İrlanda'ya kaç fatura kesildi?", ("invoice_count", ["EIRE"], YEAR_2011, [], [])),
    ("Aralık 2010'da ülkelere göre satılan adet nedir?",
     ("sold_qty", [], ("2010-12-01 00:00:00", "2011-01-01 00:00:00"), [], [])),
    ("2011'de İngiltere dışındaki ülkeler arasında net satışı en yüksek 3 ülke hangisi?",
     ("net_sales", ["United Kingdom"], YEAR_2011, [], [])),
    # An explicit metric ("satılan adede göre", with t → d softening) settles "en çok satan".
    ("Kasım 2011'de satılan adede göre en çok satan 5 ürün hangisi?",
     ("sold_qty", [], ("2011-11-01 00:00:00", "2011-12-01 00:00:00"), [], [])),
    ("2011 yılının aylık net satışlarını göster", ("net_sales", [], YEAR_2011, [], [])),
    ("2011'in ilk çeyreğinde iade tutarı en yüksek ay hangisi?",
     ("credit", [], ("2011-01-01 00:00:00", "2011-04-01 00:00:00"), [], [])),
    # Two metrics are asked for, so neither is "the" metric; the pilot models read this as all of December.
    ("9 Aralık 2011'de brüt satış ve net satış ne kadardı?",
     (None, [], ("2011-12-09 00:00:00", "2011-12-10 00:00:00"), [], [])),
    ("2011'de en iyi ürünümüz hangisiydi?", (None, [], YEAR_2011, ["metric"], [])),
    # "stoğu" is "stok" with k → ğ softening.
    ("Kasım 2011'de hangi ürünlerin stoğu azaldı?",
     (None, [], ("2011-11-01 00:00:00", "2011-12-01 00:00:00"), [], ["stok seviyesi"])),
])
def test_development_questions(question, expected):
    assert fields(question) == expected


@pytest.mark.parametrize(("question", "period", "ambiguities"), [
    ("Mayıs'ta Fransa'nın cirosu ne kadar?", ("2011-05-01 00:00:00", "2011-06-01 00:00:00"), []),
    ("Aralık ayında net satış ne kadar?", None, ["period"]),  # December exists in 2010 and 2011
    ("Dördüncü çeyrekte net satış", None, ["period"]),
    ("Üçüncü çeyrekte net satış", ("2011-07-01 00:00:00", "2011-10-01 00:00:00"), []),
    ("Son 3 ayda net satış", ("2011-10-01 00:00:00", "2012-01-01 00:00:00"), []),
    ("Mayıs ve Haziran 2011 net satışlarını karşılaştır", ("2011-05-01 00:00:00", "2011-07-01 00:00:00"), []),
    ("Ocak ve Mart 2011 net satışı", None, []),  # not contiguous: left to the model
    ("Geçen yıl Almanya'ya net satış ne kadardı?", None, ["period"]),
    ("Net satış ne kadar?", None, []),
])
def test_periods(question, period, ambiguities):
    linked = link(question, GLOSSARY)
    assert (linked.period, linked.ambiguities) == (period, ambiguities)


@pytest.mark.parametrize(("question", "countries"), [
    ("İSPANYA'nın ve IRLANDA'nın cirosu", ["Spain", "EIRE"]),
    ("Çekya'daki ve ABD'deki satış tutarı", ["Czech Republic", "USA"]),
    ("Hollanda ile Belçika'yı karşılaştır", ["Netherlands", "Belgium"]),
    ("United Kingdom and EIRE net satış", ["United Kingdom", "EIRE"]),
    ("Birleşik Krallık ve İngiltere cirosu", ["United Kingdom"]),
    ("İsveç ile İsviçre cirosu", ["Sweden", "Switzerland"]),
    ("Güney Afrika'ya satılan adet", ["RSA"]),
])
def test_countries(question, countries):
    assert link(question, GLOSSARY).countries == countries


def test_glossary_covers_every_country_in_the_data():
    assert set(GLOSSARY["countries"].values()) == UCI_COUNTRIES


@pytest.mark.parametrize(("question", "unsupported"), [
    ("En kârlı ürün hangisi?", ["alış maliyeti"]),
    ("Ürünlerin maliyeti ne kadar?", ["alış maliyeti"]),
    ("En çok alışveriş yapan müşteri kim?", ["müşteri kimliği (aktarılmıyor)"]),
    ("Stok kodu 85123A olan ürünün 2011 satış tutarı", []),  # a stock code is not a stock level
    ("Fransa ile Almanya'yı karşılaştır", []),  # "karşılaştır" is not "kâr"
])
def test_unsupported_topics(question, unsupported):
    assert link(question, GLOSSARY).unsupported == unsupported


@pytest.mark.parametrize(("question", "hints"), [
    ("Stok kodu 85123A olan ürünün 2011 satış tutarı", ["85123A"]),
    ("85099b ve 23084 kodlu ürünlerin satılan adedi", ["85099B", "23084"]),
    ("ürün kodu POST olan satırların net satışı", ["POST"]),
    ("Mayıs 2011'de net satış", []),
])
def test_product_hints(question, hints):
    assert link(question, GLOSSARY).product_hints == hints


@pytest.mark.parametrize(("question", "options"), [
    ("2011'de en iyi ürünümüz hangisiydi?", {"metric": ["sold_qty", "net_sales"]}),
    ("Aralık ayında net satış ne kadar?", {"year": [2010, 2011]}),
    ("Dördüncü çeyrekte net satış", {"year": [2010, 2011]}),
    ("Geçen yıl Almanya'ya net satış ne kadardı?", {}),  # a relative period has no buttons: the user rewrites it
    ("Mayıs 2011'de net satış", {}),
])
def test_ambiguities_come_with_the_choices_to_offer(question, options):
    assert link(question, GLOSSARY).options == options


def test_a_chosen_metric_settles_the_metric_ambiguity():
    linked = link("2011'de en iyi ürünümüz hangisiydi?", GLOSSARY, metric="sold_qty")
    assert (linked.metric, linked.ambiguities, linked.options) == ("sold_qty", [], {})


@pytest.mark.parametrize(("question", "period"), [
    ("Aralık ayında net satış ne kadar?", ("2011-12-01 00:00:00", "2012-01-01 00:00:00")),
    ("Dördüncü çeyrekte net satış", ("2011-10-01 00:00:00", "2012-01-01 00:00:00")),
])
def test_a_chosen_year_places_the_period(question, period):
    linked = link(question, GLOSSARY, year=2011)
    assert (linked.period, linked.ambiguities, linked.options) == (period, [], {})


def test_a_year_in_the_question_wins_over_a_chosen_year():
    assert link("Aralık 2010 net satış", GLOSSARY, year=2011).period == ("2010-12-01 00:00:00", "2011-01-01 00:00:00")


def test_a_chosen_year_does_not_drop_a_year_written_in_the_question():
    year = ("2011-01-01 00:00:00", "2012-01-01 00:00:00")
    assert link("2011'de en iyi ürünümüz hangisiydi?", GLOSSARY, metric="net_sales", year=2011).period == year
