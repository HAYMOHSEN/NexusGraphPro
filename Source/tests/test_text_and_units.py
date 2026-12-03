import pytest

from nexusgraph.core.textnorm import index_terms, normalize_digits, normalize_text
from nexusgraph.core.units import format_value, parse_number, read_quantity, unit_from_label, NUMBER_RE


def test_arabic_indic_digits_and_separators():
    assert normalize_digits("٦٨٫٥٪") == "68.5%"
    assert normalize_digits("۱۲۳") == "123"


def test_arabic_normalisation_variants_match():
    assert normalize_text("الكفاءة") == normalize_text("الكفاءه")
    assert normalize_text("إنتاج") == normalize_text("انتاج")
    assert normalize_text("كَفَاءَة") == normalize_text("كفاءة")


@pytest.mark.parametrize("a,b", [
    ("الهيدروجين", "هيدروجين"),
    ("والكهرباء", "الكهرباء"),
    ("المحللات", "المحلل"),
    ("electrolyzers", "electrolyzer"),
    ("capacities", "capacity"),
    ("stored", "storing"),
])
def test_light_stemming_groups_word_forms(a, b):
    assert index_terms(a) == index_terms(b)


def test_tokens_exclude_punctuation_and_stop_words():
    terms = index_terms("الهيدروجين، والكهرباء؟ the and of")
    assert all("،" not in t and "؟" not in t for t in terms)
    assert len(terms) == 2


@pytest.mark.parametrize("text,value", [
    ("1,250,000", 1250000.0), ("1.250.000", 1250000.0), ("1.250,5", 1250.5), ("68,5", 68.5),
    ("68.5", 68.5), ("12,800", 12800.0), ("-3.5", -3.5), ("0,5", 0.5),
])
def test_parse_number(text, value):
    assert parse_number(text) == pytest.approx(value)


def _q(text, currency=None):
    m = NUMBER_RE.search(text)
    return read_quantity(text, m.start("num"), m.end("num"), currency)


@pytest.mark.parametrize("text,dim,base", [
    ("5 MW", "power", 5e6),
    ("5000 kW", "power", 5e6),
    ("68.5%", "percent", 68.5),
    ("4.6 million dollars", "cur:USD", 4.6e6),
    ("620 tons per year", "mass/time", 620e3 / 8760),
    ("620 t/yr", "mass/time", 620e3 / 8760),
    ("12 ميغاواط", "power", 12e6),
    ("9.6 مليون دولار", "cur:USD", 9.6e6),
    ("350 bar", "pressure", 350.0),
    ("40k", "", 40000.0),
    ("25 hectares", "area", 250000.0),
    ("3 دونم", "area", 3000.0),
])
def test_quantities_are_unit_aware(text, dim, base):
    q = _q(text)
    assert q.dim == dim
    assert q.base == pytest.approx(base)


def test_currency_prefix_with_letter_scale():
    q = _q("5m", currency="USD")
    assert q.base == pytest.approx(5e6)
    assert _q("5 m").dim == "length"  # without a currency "m" means metres


def test_unit_from_label():
    assert unit_from_label("Solar PV capacity (MW)")[:2] == ("MW", "power")
    assert unit_from_label("Capex (USD)")[1] == "cur:USD"
    unit, dim, factor, cleaned = unit_from_label("Cost (USD m)")
    assert dim == "cur:USD" and factor == 1e6 and cleaned == "Cost"
    assert unit_from_label("Notes (see appendix)") is None


def test_format_value():
    assert format_value(4600000.0) == "4,600,000"
    assert format_value(68.5) == "68.5"
