"""Plain data structures shared by the engine and the UI (all picklable)."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple

# Structured locations are stored as "kind|arg|arg" strings and rendered per language by
# nexusgraph.i18n.format_location (e.g. "page|4" -> "Page 4" / "صفحة 4").


@dataclass
class TableRow:
    location: str
    cells: List[str]
    headers: Optional[List[str]] = None


@dataclass
class DocumentChunk:
    location: str
    text: str
    title: str = ""  # nearest heading, when the format has one
    lines: List[Tuple[str, str]] = field(default_factory=list)  # (precise location, line text)
    rows: List[TableRow] = field(default_factory=list)


# Parse status codes (stored in the documents table; rendered by i18n).
STATUS_OK = "ok"
STATUS_EMPTY = "empty"
STATUS_TOO_LARGE = "too_large"
STATUS_ENCRYPTED = "encrypted"
STATUS_UNSUPPORTED = "unsupported"
STATUS_INVALID = "invalid"
STATUS_TIMEOUT = "timeout"
STATUS_ERROR = "error"
STATUS_MISSING = "missing"
PROBLEM_STATUSES = {
    STATUS_EMPTY,
    STATUS_TOO_LARGE,
    STATUS_ENCRYPTED,
    STATUS_UNSUPPORTED,
    STATUS_INVALID,
    STATUS_TIMEOUT,
    STATUS_ERROR,
    STATUS_MISSING,
}


@dataclass
class ParseResult:
    status: str
    chunks: List[DocumentChunk] = field(default_factory=list)
    message: str = ""


@dataclass
class QuantitativeClaim:
    concept: str  # display label ("electrolyzer efficiency")
    value: float
    unit: str
    location: str
    snippet: str
    doc_name: str = ""
    doc_path: str = ""
    concept_key: str = ""  # stemmed key used for matching
    dim: str = ""
    base_value: float = 0.0
    value_text: str = ""  # the quantity exactly as written ("$4.6 million")
    doc_mtime: float = 0.0


@dataclass
class ContradictionAlert:
    concept: str
    draft_value: float
    draft_unit: str
    draft_location: str
    draft_snippet: str
    existing_value: float
    existing_unit: str
    existing_doc: str
    existing_location: str
    existing_snippet: str
    diff_percent: float
    severity: str  # "HIGH", "MEDIUM", "LOW", "OK" (confirmations)
    existing_path: str = ""
    draft_value_text: str = ""
    existing_value_text: str = ""
    dim: str = ""
    key: str = ""  # stable id used for dismissals


@dataclass
class RadarResult:
    draft_name: str
    draft_path: str
    draft_claims: int
    library_claims: int
    conflicts: List[ContradictionAlert] = field(default_factory=list)
    confirmed: List[ContradictionAlert] = field(default_factory=list)
    new_values: List[QuantitativeClaim] = field(default_factory=list)
    dismissed_count: int = 0
    parse_status: str = STATUS_OK
    parse_message: str = ""


@dataclass
class MetricOccurrence:
    doc_id: int
    doc_name: str
    doc_path: str
    location: str
    value: float
    unit: str
    base_value: float
    value_text: str
    snippet: str
    doc_mtime: float


@dataclass
class MetricGroup:
    concept_key: str
    label: str
    dim: str
    occurrences: List[MetricOccurrence]
    spread_percent: float  # (max-min)/|reference| * 100 across documents
    doc_count: int

    @property
    def consistent(self) -> bool:
        return self.spread_percent <= 0.0


@dataclass
class SearchHit:
    doc_id: int
    doc_name: str
    doc_path: str
    location: str
    snippet: str  # plain text
    score: float
    snippet_html: str = ""  # escaped HTML with <b> highlights
    title: str = ""
    ext: str = ""
    relevance: float = 0.0  # 0..1 relative to the best hit
    duplicates: int = 0


@dataclass
class GraphNode:
    node_id: str
    label: str
    node_type: str  # "document" or "concept"
    weight: int = 1
    meta: str = ""
    path: str = ""
    x: float = 0.0
    y: float = 0.0


@dataclass
class GraphEdge:
    source: str
    target: str
    weight: float = 1.0
    label: str = ""


@dataclass
class DocumentInfo:
    id: int
    name: str
    path: str
    ext: str
    size: int
    mtime: float
    status: str
    message: str
    indexed_at: str
    chunk_count: int
    claim_count: int
    file_hash: str
    duplicate_of: str = ""
