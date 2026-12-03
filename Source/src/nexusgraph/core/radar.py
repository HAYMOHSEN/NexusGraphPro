"""Contradiction Radar: extract numeric facts and compare them across documents.

A *claim* is "concept -> quantity" found in a sentence ("Electrolyzer efficiency: 68.5%",
"تبلغ القدرة الشمسية 12 ميغاواط", "Total budget of $4.6 million") or in a table row
("Solar PV capacity (MW) | 12"). Claims with similar concepts and the same physical
dimension are compared after unit conversion, so "5 MW" and "5,000 kW" agree.
"""
from __future__ import annotations

import hashlib
import re
import statistics
from collections import Counter, defaultdict
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .models import (
    ContradictionAlert,
    DocumentChunk,
    MetricGroup,
    MetricOccurrence,
    QuantitativeClaim,
    RadarResult,
    TableRow,
)
from .textnorm import STOP_WORDS, normalize_arabic, normalize_digits, norm_token, stem
from .units import CURRENCY_PREFIXES, NUMBER_RE, Quantity, currency_before, read_quantity, unit_from_label

MAX_CLAIMS_PER_DOC = 20_000
SIMILARITY_THRESHOLD = 0.6

_APPROX = (
    r"(?:\s*(?:about|approximately|approx\.?|around|roughly|nearly|almost|circa|ca\.|some|just over|"
    r"just under|over|under|up to|at least|at most|more than|less than|~|≈|حوالي|نحو|قرابه|ما يقارب|"
    r"اكثر من|اقل من|ما لا يقل عن))?"
)
_SEP = (
    r"(?::|=|≈|~|\bis\b|\bwas\b|\bare\b|\bwere\b|\bof\b|\bat\b|\breached\b|\breaches\b|\breach\b|"
    r"\btotal(?:s|ed|led|ing)?\b|\bequals?\b|\bequalled\b|\bstands at\b|\bstood at\b|\bamounts? to\b|"
    r"\bcomes? to\b|\bset (?:at|to)\b|\bremains?\b|\bremained\b|\bbecomes?\b|\bestimated at\b|\bexpected at\b|"
    r"\b(?:increased|rose|decreased|fell|grew|dropped|declined|improved|reduced|raised|lowered|"
    r"climbed|jumped|changed|revised|adjusted|updated|corrected)\s+(?:to|at)\b|"
    r"بلغت|بلغ|تبلغ|يبلغ|وصلت|وصل|تصل|يصل|تساوي|يساوي|تعادل|يعادل|قدرها|قدره|بقيمه|بمقدار|هي|هو|"
    r"تقدر ب|يقدر ب|تقدر بنحو|يقدر بنحو|ارتفعت الى|ارتفع الى|انخفضت الى|انخفض الى|تراجعت الى|تراجع الى|"
    r"زادت الى|زاد الى)"
)
_TAIL_RE = re.compile(r"(?P<before>.*?)\s*(?P<sep>" + _SEP + r")" + _APPROX + r"\s*$", re.IGNORECASE | re.DOTALL)
_AR_VERB_FIRST = re.compile(
    r"(?:^|\s)و?(?P<sep>بلغت|بلغ|تبلغ|يبلغ|وصلت|وصل|تصل|يصل|تقدر|يقدر|قدرت|قدر|تساوي|يساوي|ارتفعت|ارتفع|"
    r"انخفضت|انخفض|تراجعت|تراجع|زادت|زاد)\s+(?P<concept>[^\d]{3,90}?)\s*"
    r"(?:الى|ب|بنحو|بحوالي|حوالي|نحو|قرابه|ما يقارب)?\s*$"
)
_CLAUSE_SPLIT = re.compile(
    r"[.;!?،؛؟()\[\]{}\"“”«»]|\s[-–—]\s|,\s|\b(?:and|but|while|whereas|however|although|whilst|then)\b"
    r"|(?:^|\s)(?:بينما|لكن|كما|حيث|اما|ثم)(?=\s)",
    re.IGNORECASE,
)
_REFERENCE_WORDS = {
    "page", "pages", "slide", "figure", "fig", "table", "section", "chapter", "ref", "reference", "no",
    "number", "id", "code", "tel", "phone", "fax", "ext", "version", "ver", "rev", "revision", "iso", "en",
    "iec", "ieee", "item", "step", "line", "row", "column", "appendix", "annex", "vol", "issue",
    "صفحه", "شريحه", "شكل", "جدول", "قسم", "فصل", "رقم", "هاتف", "اصدار", "بند", "ملحق", "سطر", "مرجع",
}
_GENERIC = {"total", "value", "values", "amount", "number", "figure", "result", "results", "data", "item",
            "قيمه", "مجموع", "اجمالي", "رقم", "عدد", "نتيجه"}
_YEAR_WORDS = {"year", "years", "date", "commissioning", "deadline", "completion", "start", "launch",
               "سنه", "عام", "تاريخ", "موعد"}
_YEAR_TOKEN = re.compile(r"^(19|20)\d\d$")
_WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)


# --------------------------------------------------------------------------- concepts
def _concept_token_spans(text: str) -> List[Tuple[str, int, int]]:
    """(stem, start, end) of meaningful concept tokens; keeps years, drops other numbers/stop words."""
    out: List[Tuple[str, int, int]] = []
    for m in _WORD_RE.finditer(text):
        surface = m.group(0)
        n = norm_token(surface)
        if _YEAR_TOKEN.match(n):
            out.append((n, m.start(), m.end()))
            continue
        if any(ch.isdigit() for ch in n) and not any(ch.isalpha() for ch in n):
            continue
        if len(n) < 2 or n in STOP_WORDS:
            continue
        out.append((stem(n), m.start(), m.end()))
    return out


def concept_tokens(text: str) -> List[Tuple[str, str]]:
    return [(st, text[a:b]) for st, a, b in _concept_token_spans(text)]


def make_concept(text: str, max_words: int = 5) -> Optional[Tuple[str, str]]:
    """Return (concept_key, display label) or None when the phrase is not a usable concept."""
    spans = _concept_token_spans(text)
    if not spans:
        return None
    spans = spans[-max_words:]
    stems = [s for s, _a, _b in spans]
    words = [s for s in stems if not _YEAR_TOKEN.match(s)]
    if not words:
        return None
    if all(norm_token(w) in _GENERIC or w in _GENERIC for w in words):
        return None
    last_surface = text[spans[-1][1]:spans[-1][2]]
    if norm_token(last_surface) in _REFERENCE_WORDS or stems[-1] in _REFERENCE_WORDS:
        return None
    if max(len(w) for w in words) < 3:
        return None
    label = " ".join(text[spans[0][1]:spans[-1][2]].split())
    return " ".join(stems), label


def _key_set(key: str) -> Set[str]:
    return set(key.split())


def concept_similarity(k1: str, k2: str) -> float:
    s1, s2 = _key_set(k1), _key_set(k2)
    if not s1 or not s2:
        return 0.0
    y1 = {t for t in s1 if _YEAR_TOKEN.match(t)}
    y2 = {t for t in s2 if _YEAR_TOKEN.match(t)}
    if y1 and y2 and not (y1 & y2):
        return 0.0  # explicitly about different years
    w1, w2 = s1 - y1, s2 - y2
    if not (w1 & w2):
        return 0.0
    return len(s1 & s2) / len(s1 | s2)


def group_key(key: str) -> str:
    return " ".join(sorted(_key_set(key)))


# --------------------------------------------------------------------------- extraction
_AR_DIACRITIC_CHARS = set(chr(c) for c in list(range(0x0610, 0x061B)) + list(range(0x064B, 0x0660)) + [0x0670, 0x0640]
                         + list(range(0x06D6, 0x06EE)))


def _prepare_line(line: str) -> str:
    return normalize_arabic(normalize_digits(line))


def _prepare_line_mapped(line: str) -> Tuple[str, List[int]]:
    """Normalised line plus, for every character, its index in the original line."""
    out: List[str] = []
    idx: List[int] = []
    for i, ch in enumerate(normalize_digits(line)):
        if ch in _AR_DIACRITIC_CHARS:
            continue
        out.append(normalize_arabic(ch) or ch)
        idx.append(i)
    return "".join(out), idx


def _original_span(original: str, work: str, idx_map: List[int], fragment: str, before: int) -> str:
    frag = fragment.strip()
    if not frag:
        return fragment
    pos = work.rfind(frag, 0, before)
    if pos < 0:
        return fragment
    a = idx_map[pos]
    b = idx_map[min(pos + len(frag) - 1, len(idx_map) - 1)]
    return original[a : b + 1]


def _is_bad_number_context(line: str, start: int, end: int) -> bool:
    after = line[end : end + 3]
    before = line[max(0, start - 3) : start]
    if re.match(r"\s*[:/]\d", after) or re.match(r"\s*[-–]\s*\d", after):
        return True  # time 10:30, date 05/01, range 5-7
    if re.search(r"\d\s*[-–/:]\s*$", before):
        return True
    return False


def _year_claim_allowed(concept_label: str) -> bool:
    return any(norm_token(w) in _YEAR_WORDS for w in re.split(r"\s+", concept_label))


def _claim_from_quantity(
    q: Quantity, concept_text: str, location: str, snippet: str, label_unit_source: str = ""
) -> Optional[QuantitativeClaim]:
    unit, dim, base = q.unit, q.dim, q.base
    if not dim and label_unit_source:
        lu = unit_from_label(label_unit_source)
        if lu:
            unit, dim, factor, _cleaned = lu
            base = q.value * factor
    concept_src = concept_text
    lu2 = unit_from_label(concept_text)
    if lu2:
        concept_src = lu2[3]
        if not dim:
            unit, dim, factor, _c = lu2
            base = q.value * factor
    made = make_concept(concept_src)
    if not made:
        return None
    key, label = made
    value = q.value
    if not dim:
        if float(value).is_integer() and 1900 <= value <= 2100:
            if not _year_claim_allowed(label):
                return None
            dim = "year"
        elif abs(value) > 1e12:
            return None
    return QuantitativeClaim(
        concept=label,
        value=value,
        unit=unit,
        location=location,
        snippet=snippet[:240],
        concept_key=key,
        dim=dim,
        base_value=base,
        value_text=q.text if (q.unit_in_text or not unit) else (f"{q.text}{unit}" if unit == "%" else f"{q.text} {unit}"),
    )


def extract_from_line(line: str, location: str) -> List[QuantitativeClaim]:
    original = line.strip()
    if len(original) < 4:
        return []
    work, idx_map = _prepare_line_mapped(original)
    claims: List[QuantitativeClaim] = []
    last_end = 0
    for m in NUMBER_RE.finditer(work):
        start, end = m.start("num"), m.end("num")
        if start < last_end:
            continue
        if _is_bad_number_context(work, start, end):
            continue
        prefix = work[:start]
        cur = currency_before(prefix)
        currency = None
        prefix_text = ""
        if cur:
            currency, plen = cur
            prefix_text = prefix[len(prefix) - plen:]
            prefix = prefix[: len(prefix) - plen]
        q = read_quantity(work, start, end, currency, prefix_text)
        if q is None:
            continue
        # show the value as written (original Arabic letters, not the normalised form)
        s0 = start - len(prefix_text)
        if 0 <= s0 < len(idx_map) and q.end - 1 < len(idx_map):
            q.text = original[idx_map[s0] : idx_map[q.end - 1] + 1].strip()
        segment = prefix[last_end:] if last_end < len(prefix) else ""
        last_end = q.end
        if not segment.strip():
            continue
        concept_text = None
        unit_source = ""
        tail = _TAIL_RE.match(segment)
        if tail:
            before = tail.group("before")
            lu = unit_from_label(before)
            if lu:
                unit_source = before
                before = lu[3]
            parts = _CLAUSE_SPLIT.split(before)
            concept_text = parts[-1] if parts else before
            if not concept_text.strip() and len(parts) > 1:
                concept_text = parts[-2]
        else:
            clause = _CLAUSE_SPLIT.split(segment)[-1]
            verb = _AR_VERB_FIRST.search(clause)
            if verb:
                concept_text = verb.group("concept")
        if not concept_text or not concept_text.strip():
            continue
        concept_text = _original_span(original, work, idx_map, concept_text, start)
        claim = _claim_from_quantity(q, concept_text, location, original, label_unit_source=unit_source)
        if claim:
            claims.append(claim)
    return claims


_CELL_PREFIX_OK = {"(", "+", "-", "~", "≈", "<", ">", "<=", ">="}


def _cell_quantity(cell: str) -> Optional[Quantity]:
    """A cell counts as numeric only when the whole cell is a quantity ("12", "68.5%", "$4.2m")."""
    work = _prepare_line(cell.strip())
    if not work:
        return None
    m = NUMBER_RE.search(work)
    if not m:
        return None
    prefix = work[: m.start("num")].strip()
    currency = None
    if prefix:
        if prefix in CURRENCY_PREFIXES:
            currency = CURRENCY_PREFIXES[prefix]
        elif prefix not in _CELL_PREFIX_OK:
            return None
    q = read_quantity(work, m.start("num"), m.end("num"), currency, prefix if currency else "")
    if q is None:
        return None
    if work[q.end :].strip(" )"):
        return None
    return q


def extract_from_row(row: TableRow) -> List[QuantitativeClaim]:
    cells = [c.strip() for c in row.cells]
    if len([c for c in cells if c]) < 2:
        return []
    numeric: Dict[int, Quantity] = {}
    label_idx: Optional[int] = None
    for i, c in enumerate(cells):
        if not c:
            continue
        q = _cell_quantity(c)
        if q is not None:
            numeric[i] = q
        elif label_idx is None and any(ch.isalpha() for ch in c):
            label_idx = i
    if not numeric:
        return []
    headers = row.headers or []
    if label_idx is None:
        # record-style row: first column is a key such as a year ("2026 | 12 | 4.2")
        first = min(numeric)
        if headers and first == 0 and len(numeric) >= 2:
            label_idx = 0
            numeric.pop(0)
        else:
            return []
    label = cells[label_idx]
    multi = len([i for i in numeric if i != label_idx]) > 1
    snippet = " | ".join(c for c in cells if c)
    claims: List[QuantitativeClaim] = []
    for i, q in sorted(numeric.items()):
        if i == label_idx:
            continue
        header = headers[i].strip() if i < len(headers) and headers[i] else ""
        header_clean = header
        lu = unit_from_label(header) if header else None
        if lu:
            header_clean = lu[3]
        if multi and header_clean:
            concept_text = f"{label} {header_clean}"
        elif label_idx == 0 and headers and _YEAR_TOKEN.match(label.strip()) and header_clean:
            concept_text = f"{header_clean} {label}"
        else:
            concept_text = label
        loc_snip = f"{label} · {header}: {cells[i]}" if header else snippet
        claim = _claim_from_quantity(q, concept_text, row.location, loc_snip if multi else snippet, label_unit_source=header)
        if claim:
            claims.append(claim)
    return claims


def extract_claims(
    chunks: Sequence[DocumentChunk], doc_name: str = "", doc_path: str = "", doc_mtime: float = 0.0
) -> List[QuantitativeClaim]:
    claims: List[QuantitativeClaim] = []
    seen: Set[Tuple[str, float, str, str]] = set()
    row_locations: Set[str] = set()
    for ch in chunks:
        for row in ch.rows:
            row_locations.add(row.location)
            for c in extract_from_row(row):
                _add(claims, seen, c)
        lines = ch.lines or [(ch.location, ln) for ln in ch.text.splitlines()]
        for loc, text in lines:
            if loc in row_locations and " | " in text:
                continue  # already handled as a table row
            for c in extract_from_line(text, loc):
                _add(claims, seen, c)
        if len(claims) >= MAX_CLAIMS_PER_DOC:
            break
    for c in claims:
        c.doc_name, c.doc_path, c.doc_mtime = doc_name, doc_path, doc_mtime
    return claims[:MAX_CLAIMS_PER_DOC]


def _add(claims: List[QuantitativeClaim], seen: Set, c: QuantitativeClaim) -> None:
    key = (c.concept_key, round(c.base_value, 9), c.dim, c.location)
    if key not in seen:
        seen.add(key)
        claims.append(c)


# --------------------------------------------------------------------------- comparison
def relative_diff(draft: float, ref: float) -> float:
    denom = max(abs(ref), abs(draft) * 1e-9, 1e-12)
    return abs(draft - ref) / denom * 100.0


def severity_for(diff_pct: float, dim: str, draft: float, ref: float) -> str:
    if dim == "year":
        return "HIGH" if abs(draft - ref) >= 2 else "MEDIUM"
    if diff_pct >= 15.0:
        return "HIGH"
    if diff_pct >= 5.0:
        return "MEDIUM"
    return "LOW"


def alert_key(draft: QuantitativeClaim, ref: QuantitativeClaim) -> str:
    raw = f"{group_key(draft.concept_key)}|{draft.dim}|{draft.base_value:.9g}|{ref.doc_path}|{ref.location}|{ref.base_value:.9g}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:20]


def _alert(draft: QuantitativeClaim, ref: QuantitativeClaim, diff: float, severity: str) -> ContradictionAlert:
    return ContradictionAlert(
        concept=draft.concept,
        draft_value=draft.value,
        draft_unit=draft.unit,
        draft_location=draft.location,
        draft_snippet=draft.snippet,
        existing_value=ref.value,
        existing_unit=ref.unit,
        existing_doc=ref.doc_name,
        existing_location=ref.location,
        existing_snippet=ref.snippet,
        diff_percent=round(diff, 2),
        severity=severity,
        existing_path=ref.doc_path,
        draft_value_text=draft.value_text,
        existing_value_text=ref.value_text,
        dim=draft.dim,
        key=alert_key(draft, ref),
    )


class _ClaimIndex:
    def __init__(self, claims: Iterable[QuantitativeClaim]):
        self.claims = list(claims)
        self.by_token: Dict[str, List[int]] = defaultdict(list)
        for i, c in enumerate(self.claims):
            for t in _key_set(c.concept_key):
                if not _YEAR_TOKEN.match(t):
                    self.by_token[t].append(i)

    def candidates(self, claim: QuantitativeClaim) -> List[Tuple[float, QuantitativeClaim]]:
        ids: Set[int] = set()
        for t in _key_set(claim.concept_key):
            ids.update(self.by_token.get(t, ()))
        out = []
        for i in ids:
            ref = self.claims[i]
            if ref.dim != claim.dim:
                continue
            sim = concept_similarity(claim.concept_key, ref.concept_key)
            if sim >= SIMILARITY_THRESHOLD:
                out.append((sim, ref))
        return out


def check_draft(
    draft_claims: Sequence[QuantitativeClaim],
    library_claims: Sequence[QuantitativeClaim],
    tolerance_pct: float = 1.0,
    dismissed: Optional[Set[str]] = None,
    draft_name: str = "",
    draft_path: str = "",
) -> RadarResult:
    dismissed = dismissed or set()
    index = _ClaimIndex(library_claims)
    result = RadarResult(draft_name=draft_name, draft_path=draft_path, draft_claims=len(draft_claims),
                         library_claims=len(library_claims))
    seen_conflicts: Set[str] = set()
    for dc in draft_claims:
        cands = index.candidates(dc)
        if not cands:
            result.new_values.append(dc)
            continue
        best_confirm: Optional[Tuple[float, float, QuantitativeClaim]] = None
        for sim, ref in cands:
            diff = relative_diff(dc.base_value, ref.base_value)
            within = (dc.base_value == ref.base_value) if dc.dim == "year" else diff <= tolerance_pct
            if within:
                if best_confirm is None or (sim, -diff) > (best_confirm[0], -best_confirm[1]):
                    best_confirm = (sim, diff, ref)
                continue
            a = _alert(dc, ref, diff, severity_for(diff, dc.dim, dc.base_value, ref.base_value))
            if a.key in seen_conflicts:
                continue
            seen_conflicts.add(a.key)
            if a.key in dismissed:
                result.dismissed_count += 1
                continue
            result.conflicts.append(a)
        if best_confirm is not None:
            sim, diff, ref = best_confirm
            result.confirmed.append(_alert(dc, ref, diff, "OK"))
    order = {"HIGH": 0, "MEDIUM": 1, "LOW": 2}
    result.conflicts.sort(key=lambda a: (order.get(a.severity, 3), -a.diff_percent))
    return result


# Backwards-compatible facade used by the 1.x tests.
class ContradictionRadar:
    @staticmethod
    def extract_claims(chunks, doc_name: str = "", doc_path: str = "") -> List[QuantitativeClaim]:
        return extract_claims(chunks, doc_name=doc_name, doc_path=doc_path)

    @staticmethod
    def detect_contradictions(draft_claims, kb_claims, tolerance_pct: float = 1.0) -> List[ContradictionAlert]:
        return check_draft(draft_claims, kb_claims, tolerance_pct).conflicts


# --------------------------------------------------------------------------- library audit
def audit_library(claims: Sequence[QuantitativeClaim], tolerance_pct: float = 1.0,
                  doc_ids: Optional[Dict[str, int]] = None) -> List[MetricGroup]:
    """Group the library's facts by concept and measure how much each one varies."""
    groups: Dict[Tuple[str, str], List[QuantitativeClaim]] = defaultdict(list)
    for c in claims:
        groups[(group_key(c.concept_key), c.dim)].append(c)
    out: List[MetricGroup] = []
    for (gkey, dim), items in groups.items():
        if len(items) < 2:
            continue
        docs = {c.doc_path for c in items}
        values = [c.base_value for c in items]
        lo, hi = min(values), max(values)
        if dim == "year":
            spread = 0.0 if lo == hi else 100.0 * (hi - lo)
        else:
            ref = abs(statistics.median(values)) or max(abs(lo), abs(hi)) or 1e-12
            spread = (hi - lo) / ref * 100.0
        if spread <= tolerance_pct:
            spread = 0.0
        label = Counter(c.concept for c in items).most_common(1)[0][0]
        occ = [
            MetricOccurrence(
                doc_id=(doc_ids or {}).get(c.doc_path, 0),
                doc_name=c.doc_name,
                doc_path=c.doc_path,
                location=c.location,
                value=c.value,
                unit=c.unit,
                base_value=c.base_value,
                value_text=c.value_text,
                snippet=c.snippet,
                doc_mtime=c.doc_mtime,
            )
            for c in sorted(items, key=lambda c: (c.doc_mtime, c.doc_name, c.location))
        ]
        out.append(MetricGroup(concept_key=gkey, label=label, dim=dim, occurrences=occ,
                               spread_percent=round(spread, 2), doc_count=len(docs)))
    out.sort(key=lambda g: (g.spread_percent <= 0, -min(g.doc_count, 50), -g.spread_percent, g.label))
    return out
