"""Ranked bilingual keyword search (BM25) over the local index.

Queries and documents go through the same normalisation (Arabic letter variants and
diacritics, Arabic-Indic digits, case) and light stemming, so "الكفاءة", "كفاءه" and
"والكفاءة" match each other, as do "electrolyzer" and "electrolyzers". Words that are
only partly typed match by prefix. "Quoted phrases" must appear exactly.
"""
from __future__ import annotations

import html
import math
import re
from collections import defaultdict
from typing import Dict, List, Optional, Set, Tuple

from .database import LibraryDB
from .models import SearchHit
from .textnorm import index_terms, is_indexable, iter_tokens, norm_token, normalize_text, stem

K1 = 1.2
B = 0.75
PREFIX_WEIGHT = 0.55
MAX_PER_DOC = 4
SNIPPET_CHARS = 260
_QUOTED = re.compile(r'"([^"]+)"|“([^”]+)”|«([^»]+)»')


def parse_query(query: str) -> Tuple[List[str], List[str]]:
    """Return (stemmed terms, normalised exact phrases)."""
    phrases: List[str] = []
    for m in _QUOTED.finditer(query):
        p = next(g for g in m.groups() if g)
        if p.strip():
            phrases.append(" ".join(normalize_text(p).split()))
    terms = index_terms(query)
    seen: Set[str] = set()
    uniq = [t for t in terms if not (t in seen or seen.add(t))]
    return uniq, phrases


class SearchEngine:
    def __init__(self, db: LibraryDB):
        self.db = db

    def search(self, query: str, limit: int = 40, extensions: Optional[Set[str]] = None) -> List[SearchHit]:
        terms, phrases = parse_query(query)
        if not terms:
            return []
        n_chunks, avgdl = self.db.corpus_stats()
        if n_chunks == 0:
            return []
        avgdl = avgdl or 1.0

        exact = self.db.lookup_terms(terms)
        # term -> list of (term_id, weight)
        expansions: Dict[str, List[Tuple[int, float]]] = defaultdict(list)
        for t in terms:
            if t in exact:
                expansions[t].append((exact[t], 1.0))
            if len(t) >= 3:
                for _pt, pid in self.db.prefix_terms(t, limit=20).items():
                    expansions[t].append((pid, PREFIX_WEIGHT))

        entries: Dict[int, List[Tuple[str, int, float, float]]] = defaultdict(list)
        for t, ids in expansions.items():
            for term_id, weight in ids:
                plist = self.db.postings(term_id)
                if not plist:
                    continue
                df = len(plist)
                idf = math.log(1.0 + (n_chunks - df + 0.5) / (df + 0.5))
                for chunk_id, tf in plist:
                    entries[chunk_id].append((t, tf, idf, weight))
        if not entries:
            return []

        lengths = self.db.chunk_lengths(list(entries))
        n_terms = len(terms)
        final: Dict[int, float] = {}
        for chunk_id, items in entries.items():
            dl = lengths.get(chunk_id) or avgdl
            norm = K1 * (1 - B + B * dl / avgdl)
            per_term: Dict[str, float] = {}
            for t, tf, idf, weight in items:
                part = weight * idf * (tf * (K1 + 1)) / (tf + norm)
                if part > per_term.get(t, 0.0):
                    per_term[t] = part
            coverage = len(per_term) / n_terms
            final[chunk_id] = sum(per_term.values()) * (0.35 + 0.65 * coverage * coverage)

        ranked = sorted(final.items(), key=lambda kv: kv[1], reverse=True)[: max(limit * 6, 200)]
        details = self.db.chunk_details([cid for cid, _ in ranked])
        hits: List[SearchHit] = []
        per_doc: Dict[int, int] = defaultdict(int)
        seen_content: Dict[Tuple[str, str], SearchHit] = {}
        stems_wanted = set(terms)
        for chunk_id, score in ranked:
            det = details.get(chunk_id)
            if not det:
                continue
            doc_id, name, path, ext, fhash, location, title, text = det
            if extensions and ext not in extensions:
                continue
            if phrases:
                norm_text = " ".join(normalize_text(text).split())
                if not all(p in norm_text for p in phrases):
                    continue
            dup_key = (fhash, location)
            if fhash and dup_key in seen_content:
                seen_content[dup_key].duplicates += 1
                continue
            if per_doc[doc_id] >= MAX_PER_DOC:
                continue
            per_doc[doc_id] += 1
            plain, rich = make_snippet(text, stems_wanted)
            hit = SearchHit(doc_id, name, path, location, plain, round(score, 4), rich, title, ext)
            if fhash:
                seen_content[dup_key] = hit
            hits.append(hit)
            if len(hits) >= limit:
                break
        if hits:
            top = hits[0].score or 1.0
            for h in hits:
                h.relevance = max(0.05, min(1.0, h.score / top))
        return hits


def _token_matches(surface: str, stems_wanted: Set[str]) -> bool:
    n = norm_token(surface)
    if not is_indexable(n):
        return False
    s = stem(n)
    if s in stems_wanted:
        return True
    return any(len(w) >= 3 and s.startswith(w) for w in stems_wanted)


def make_snippet(text: str, stems_wanted: Set[str], width: int = SNIPPET_CHARS) -> Tuple[str, str]:
    """Pick the densest window of matches; return (plain text, HTML with <b> highlights)."""
    flat = " ".join(text.split())
    spans = [(s, e) for s, e, surf in iter_tokens(flat) if _token_matches(surf, stems_wanted)]
    if not spans:
        cut = flat[:width]
        return cut + ("…" if len(flat) > width else ""), html.escape(cut) + ("…" if len(flat) > width else "")
    best_start, best_count = spans[0][0], 0
    j = 0
    for i, (s, _e) in enumerate(spans):
        while spans[j][0] < s - width // 2:
            j += 1
        count = i - j + 1
        if count > best_count:
            best_count, best_start = count, spans[j][0]
    start = max(0, best_start - 40)
    if start > 0:
        sp = flat.rfind(" ", 0, start)
        start = sp + 1 if sp >= 0 else start
    end = min(len(flat), start + width)
    if end < len(flat):
        sp = flat.find(" ", end)
        end = sp if 0 <= sp < end + 20 else end
    window = flat[start:end]
    prefix = "…" if start > 0 else ""
    suffix = "…" if end < len(flat) else ""
    parts: List[str] = []
    cursor = start
    for s_, e_ in spans:
        if s_ < start or e_ > end:
            continue
        parts.append(html.escape(flat[cursor:s_]))
        parts.append("<b>" + html.escape(flat[s_:e_]) + "</b>")
        cursor = e_
    parts.append(html.escape(flat[cursor:end]))
    return prefix + window + suffix, prefix + "".join(parts) + suffix
