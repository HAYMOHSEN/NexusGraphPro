import pytest

from nexusgraph.core.models import DocumentChunk, QuantitativeClaim, TableRow
from nexusgraph.core.radar import (
    ContradictionRadar,
    audit_library,
    check_draft,
    concept_similarity,
    extract_from_line,
    extract_from_row,
)


def one(text):
    claims = extract_from_line(text, "line|1")
    assert len(claims) == 1, (text, claims)
    return claims[0]


@pytest.mark.parametrize("text,concept,dim,base", [
    ("Total budget: 1,250,000 USD", "total budget", "cur:USD", 1250000.0),
    ("Project cost: $5 million", "project cost", "cur:USD", 5e6),
    ("The total project budget is about USD 9.6 million.", "total project budget", "cur:USD", 9.6e6),
    ("Capacity is 50 MW", "capacity", "power", 5e7),
    ("نسبة الكفاءة بلغت 68.5%", "نسب كفاء", "percent", 68.5),
    ("بلغت كفاءة المحلل الكهربائي ٦٨٫٥٪ في التجارب", "كفاء محلل كهربا", "percent", 68.5),
    ("وتبلغ القدرة الشمسية المركبة 12 ميغاواط", "قدر شمس مركب", "power", 12e6),
    ("Hydrogen output: 620 tons per year", "hydrogen output", "mass/time", 620e3 / 8760),
    ("LCOH of approximately 4.8 USD/kg", "lcoh", "cur:USD/mass", 4.8),
    ("Efficiency increased to 72% after the upgrade", "efficiency", "percent", 72.0),
    ("Maintenance margin (%): 12.8", "maintenanc margin", "percent", 12.8),
    ("Storage tank volume: 300 m3", "storag tank volum", "volume", 300.0),
    ("Commissioning year: 2027", "commission year", "year", 2027.0),
])
def test_sentence_extraction(text, concept, dim, base):
    c = one(text)
    assert c.concept_key == concept
    assert c.dim == dim
    assert c.base_value == pytest.approx(base)


@pytest.mark.parametrize("text", [
    "Founded in 2019",
    "Page 3 of 10",
    "See Table 4: 12",
    "Phone: 0791234567",
    "Meeting at 10:30",
    "Dates 05/01/2026",
    "The range is 5-7 MW",
    "Total: 5",
])
def test_non_claims_are_ignored(text):
    assert extract_from_line(text, "line|1") == []


def test_display_label_keeps_original_arabic_spelling():
    c = one("بلغت كفاءة المحلل الكهربائي 68.5%")
    assert c.concept == "كفاءة المحلل الكهربائي"
    assert c.value_text == "68.5%"


def test_value_text_shows_unit_once():
    assert one("Hydrogen output: 700 tons per year").value_text == "700 tons per year"
    assert one("Total project budget: $10.4 million").value_text == "$10.4 million"


def test_table_rows_with_units_in_labels_and_years_in_headers():
    rows = extract_from_row(TableRow("sheet|B|row|3", ["Capex (USD)", "4,000,000", "$4,200,000"], ["Item", "2025", "2026"]))
    assert [(c.concept, c.base_value) for c in rows] == [("Capex 2025", 4e6), ("Capex 2026", 4.2e6)]
    r = extract_from_row(TableRow("sheet|B|row|2", ["Solar PV capacity (MW)", "12"], ["Parameter", "Value"]))
    assert r[0].dim == "power" and r[0].base_value == 12e6 and r[0].value_text == "12 MW"
    assert extract_from_row(TableRow("x", ["Note", "see appendix 4"], None)) == []


def _claim(key, value, dim, doc="ref.docx", loc="line|1"):
    return QuantitativeClaim(concept=key, value=value, unit="", location=loc, snippet=key, doc_name=doc,
                             doc_path="/" + doc, concept_key=key, dim=dim, base_value=value, value_text=str(value))


def test_check_draft_unit_conversion_conflicts_confirmations_and_new_values():
    library = [_claim("electrolyzer capacity", 5e6, "power"), _claim("efficiency", 68.5, "percent"),
               _claim("budget", 9.6e6, "cur:USD")]
    draft = [_claim("electrolyzer capacity", 5e6, "power", "d"), _claim("efficiency", 72.0, "percent", "d"),
             _claim("budget", 9.6e6, "cur:EUR", "d"), _claim("tank volume", 300, "volume", "d")]
    rr = check_draft(draft, library, tolerance_pct=1.0)
    assert [a.concept for a in rr.conflicts] == ["efficiency"]
    assert rr.conflicts[0].severity == "MEDIUM" and rr.conflicts[0].diff_percent == pytest.approx(5.11, abs=0.01)
    assert [a.concept for a in rr.confirmed] == ["electrolyzer capacity"]
    # different currencies are never compared; unknown concepts are "new"
    assert {c.concept for c in rr.new_values} == {"budget", "tank volume"}


def test_tolerance_and_dismissals():
    lib = [_claim("margin", 12.8, "percent")]
    draft = [_claim("margin", 12.9, "percent", "d")]
    assert check_draft(draft, lib, 1.0).confirmed and not check_draft(draft, lib, 1.0).conflicts
    assert check_draft(draft, lib, 0.5).conflicts
    key = check_draft(draft, lib, 0.5).conflicts[0].key
    rr = check_draft(draft, lib, 0.5, dismissed={key})
    assert not rr.conflicts and rr.dismissed_count == 1


def test_year_conflicts_use_year_difference():
    rr = check_draft([_claim("commission year", 2028, "year", "d")], [_claim("commission year", 2027, "year")], 1.0)
    assert rr.conflicts and rr.conflicts[0].severity == "MEDIUM"


def test_concept_similarity_rules():
    assert concept_similarity("project budget", "total project budget") >= 0.6
    assert concept_similarity("capex 2025", "capex 2026") == 0.0
    assert concept_similarity("maintenanc margin", "profit margin") < 0.6


def test_audit_library_groups_and_spread():
    claims = [_claim("margin", 12.8, "percent", "a.xlsx"), _claim("margin", 13.5, "percent", "b.txt"),
              _claim("capacity", 5e6, "power", "a.xlsx"), _claim("capacity", 5e6, "power", "c.pptx")]
    groups = {g.concept_key: g for g in audit_library(claims, 1.0)}
    assert not groups["margin"].consistent and groups["margin"].spread_percent == pytest.approx(5.32, abs=0.05)
    assert groups["capacity"].consistent


def test_legacy_facade_still_works():
    lib = ContradictionRadar.extract_claims([DocumentChunk("x", "Annual maintenance margin: 12.8%")], doc_name="budget.md")
    draft = ContradictionRadar.extract_claims([DocumentChunk("y", "annual maintenance margin: 14.2%")])
    alerts = ContradictionRadar.detect_contradictions(draft, lib, 1.0)
    assert len(alerts) == 1 and alerts[0].existing_value == 12.8 and alerts[0].draft_value == 14.2
