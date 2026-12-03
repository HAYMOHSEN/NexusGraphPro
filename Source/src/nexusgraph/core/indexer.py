"""Incremental indexing of folders and files into the library database."""
from __future__ import annotations

import logging
import os
import threading
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, Iterable, Iterator, List, Optional, Sequence, Set, Tuple

from . import radar
from .database import LibraryDB, path_key
from .models import (
    STATUS_ERROR,
    STATUS_OK,
    STATUS_TOO_LARGE,
    DocumentChunk,
    ParseResult,
    RadarResult,
)
from .parser import compute_file_hash, is_supported, parse_text
from .safe_parse import ParserProcess
from .textnorm import concept_words, index_terms

logger = logging.getLogger(__name__)

SKIP_DIRS = {
    "node_modules", "__pycache__", ".git", ".svn", ".hg", "venv", ".venv", "$recycle.bin",
    "system volume information", "appdata", ".cache", ".idea", ".vscode",
}
MAX_FILES_PER_SCAN = 250_000
CONCEPTS_PER_DOC = 28

ProgressFn = Callable[[int, int, str], None]


@dataclass
class ScanSummary:
    total: int = 0
    indexed: int = 0
    unchanged: int = 0
    problems: int = 0
    removed: int = 0
    cancelled: bool = False
    changed_paths: List[str] = field(default_factory=list)

    def merge(self, other: "ScanSummary") -> None:
        self.total += other.total
        self.indexed += other.indexed
        self.unchanged += other.unchanged
        self.problems += other.problems
        self.removed += other.removed
        self.cancelled = self.cancelled or other.cancelled
        self.changed_paths.extend(other.changed_paths)


def iter_supported_files(folder: str, skip_hidden: bool = True, cancel: Optional[threading.Event] = None) -> Iterator[str]:
    """Walk a folder (no symlink loops, skips hidden/system/tooling folders)."""

    def onerror(err: OSError) -> None:
        logger.info("Cannot read folder %s: %s", getattr(err, "filename", "?"), err)

    count = 0
    for root, dirs, files in os.walk(folder, topdown=True, onerror=onerror, followlinks=False):
        if cancel is not None and cancel.is_set():
            return
        keep = []
        for d in dirs:
            low = d.lower()
            if low in SKIP_DIRS:
                continue
            if skip_hidden and (d.startswith(".") or d.startswith("$") or d.startswith("~") or _is_hidden(os.path.join(root, d))):
                continue
            keep.append(d)
        dirs[:] = sorted(keep)
        for f in sorted(files):
            if is_supported(f):
                count += 1
                if count > MAX_FILES_PER_SCAN:
                    logger.warning("Stopping scan of %s after %d files", folder, MAX_FILES_PER_SCAN)
                    return
                yield os.path.join(root, f)


def _is_hidden(path: str) -> bool:
    try:
        attrs = getattr(os.stat(path, follow_symlinks=False), "st_file_attributes", 0)
    except OSError:
        return True
    return bool(attrs & 0x2 or attrs & 0x4)  # FILE_ATTRIBUTE_HIDDEN | FILE_ATTRIBUTE_SYSTEM


GENERIC_CONCEPT_WORDS = {
    "approved", "status", "item", "items", "total", "expected", "update", "updated", "usd", "eur", "jod", "gbp",
    "bar", "note", "notes", "value", "values", "parameter", "parameters", "amount", "year", "years", "data",
    "number", "result", "results", "figure", "summary", "version", "draft", "document", "file", "report",
    "section", "chapter", "page", "per", "mw", "kw", "kwh", "mwh", "gw", "ton", "tons", "kg", "million",
    "billion", "thousand", "percent", "first", "last", "next", "main", "key", "general", "part", "list",
    "name", "date", "time", "type", "level", "case", "point", "points", "way", "use", "make", "made", "based",
    "need", "needs", "get", "set", "one", "two", "three", "yes", "true", "false", "none", "other", "others",
    "low", "medium", "high", "likelihood", "risk", "risks", "supplier", "mitigation", "action", "items",
    "قيمه", "مجموع", "اجمالي", "رقم", "عدد", "نتيجه", "ملخص", "سنه", "عام", "مليون", "مليار", "الف", "طن",
}
_GENERIC_STEMS = None


def _generic_stems():
    global _GENERIC_STEMS
    if _GENERIC_STEMS is None:
        from .textnorm import norm_token, stem

        _GENERIC_STEMS = {stem(norm_token(w)) for w in GENERIC_CONCEPT_WORDS}
    return _GENERIC_STEMS


def extract_concepts(chunks: Sequence[DocumentChunk], limit: int = CONCEPTS_PER_DOC) -> List[Tuple[str, str, int]]:
    """Top single words and two-word phrases of a document as (key, label, frequency)."""
    uni: Counter = Counter()
    bi: Counter = Counter()
    surfaces: Dict[str, Counter] = defaultdict(Counter)
    for ch in chunks:
        for line in ch.text.splitlines():
            words = concept_words(line)
            for i, (st, surf) in enumerate(words):
                uni[st] += 1
                surfaces[st][surf.lower() if surf.isascii() else surf] += 1
            for (s1, w1), (s2, w2) in zip(words, words[1:]):
                if s1 == s2:
                    continue
                key = f"{s1} {s2}"
                bi[key] += 1
                surfaces[key][(w1 + " " + w2).lower() if (w1 + w2).isascii() else w1 + " " + w2] += 1
    generic = _generic_stems()
    scored: List[Tuple[float, str, int]] = []
    for k, c in uni.items():
        if k not in generic:
            scored.append((float(c), k, c))
    for k, c in bi.items():
        a, b = k.split(" ", 1)
        if c >= 2 and not (a in generic and b in generic) and b not in generic:
            scored.append((c * 1.6, k, c))
    scored.sort(key=lambda t: (-t[0], t[1]))
    out: List[Tuple[str, str, int]] = []
    for _score, key, freq in scored[:limit]:
        out.append((key, surfaces[key].most_common(1)[0][0], freq))
    return out


def chunk_term_counts(chunks: Sequence[DocumentChunk]) -> List[Dict[str, int]]:
    out = []
    for ch in chunks:
        text = f"{ch.title}\n{ch.text}" if ch.title else ch.text
        out.append(dict(Counter(index_terms(text))))
    return out


class IndexService:
    def __init__(self, db: LibraryDB, parser: ParserProcess, max_file_mb: Callable[[], int] = lambda: 100,
                 skip_hidden: Callable[[], bool] = lambda: True,
                 excluded: Callable[[], Set[str]] = lambda: set()):
        self.db = db
        self.parser = parser
        self.max_file_mb = max_file_mb
        self.skip_hidden = skip_hidden
        self.excluded = excluded  # path_key()s the user removed from a watched folder

    def list_folder(self, folder: str, cancel: Optional[threading.Event] = None) -> List[str]:
        excluded = self.excluded()
        return [p for p in iter_supported_files(folder, self.skip_hidden(), cancel) if path_key(p) not in excluded]

    # ------------------------------------------------------------------ single file
    def index_file(self, path: str, force: bool = False) -> str:
        """Index one file. Returns 'indexed', 'unchanged', 'problem' or 'removed'."""
        try:
            st = os.stat(path)
        except FileNotFoundError:
            return "removed" if self.db.remove_path(path) else "unchanged"
        except OSError as exc:
            logger.info("Cannot access %s: %s", path, exc)
            self.db.store_document(path, 0, 0.0, "", STATUS_ERROR, "permission_denied")
            return "problem"
        state = self.db.get_document_state(path)
        if st.st_size > self.max_file_mb() * 1024 * 1024:
            self.db.store_document(path, st.st_size, st.st_mtime, "", STATUS_TOO_LARGE, "file_too_large")
            return "problem"
        if state and not force:
            doc_id, size, mtime, old_hash, status = state
            if status == STATUS_OK and size == st.st_size and abs(mtime - st.st_mtime) < 0.001:
                return "unchanged"
        try:
            file_hash = compute_file_hash(Path(path))
        except FileNotFoundError:
            return "removed" if self.db.remove_path(path) else "unchanged"
        except OSError as exc:
            self.db.store_document(path, st.st_size, st.st_mtime, "", STATUS_ERROR, "permission_denied")
            logger.info("Cannot read %s: %s", path, exc)
            return "problem"
        if state and not force and state[3] == file_hash and state[4] == STATUS_OK:
            self.db.touch_document(state[0], st.st_mtime, st.st_size)
            return "unchanged"

        result = self.parser.parse(path, max_bytes=self.max_file_mb() * 1024 * 1024, size_bytes=st.st_size)
        if result.message == "not_found":
            return "removed" if self.db.remove_path(path) else "unchanged"
        return self._store(path, st.st_size, st.st_mtime, file_hash, result)

    def _store(self, path: str, size: int, mtime: float, file_hash: str, result: ParseResult) -> str:
        if result.status != STATUS_OK:
            self.db.store_document(path, size, mtime, file_hash, result.status, result.message)
            return "problem"
        chunks = result.chunks
        terms = chunk_term_counts(chunks)
        concepts = extract_concepts(chunks)
        claims = radar.extract_claims(chunks, doc_name=os.path.basename(path), doc_path=path, doc_mtime=mtime)
        self.db.store_document(path, size, mtime, file_hash, STATUS_OK, result.message, chunks, terms, concepts, claims)
        return "indexed"

    # ------------------------------------------------------------------ folders & sources
    def scan_folder(self, folder: str, cancel: Optional[threading.Event] = None,
                    progress: Optional[ProgressFn] = None, done_offset: int = 0, total_hint: int = 0) -> ScanSummary:
        summary = ScanSummary()
        if not os.path.isdir(folder):
            return summary
        files = self.list_folder(folder, cancel)
        if cancel is not None and cancel.is_set():
            summary.cancelled = True
            return summary
        on_disk = {path_key(p) for p in files}
        summary.total = len(files)
        for _doc_id, p in self.db.paths_under(folder):
            if path_key(p) not in on_disk and self._missing(p):
                self.db.remove_path(p)
                summary.removed += 1
        total = total_hint or len(files)
        for i, p in enumerate(files):
            if cancel is not None and cancel.is_set():
                summary.cancelled = True
                break
            if progress:
                progress(done_offset + i, total, os.path.basename(p))
            outcome = self._safe_index(p)
            self._count(summary, outcome, p)
        return summary

    def scan_sources(self, folders: Sequence[str], files: Sequence[str], cancel: Optional[threading.Event] = None,
                     progress: Optional[ProgressFn] = None) -> ScanSummary:
        summary = ScanSummary()
        # remove documents that no longer belong to any source
        allowed_files = {path_key(f) for f in files}
        folder_prefixes = [path_key(f).rstrip("\\/") + os.sep for f in folders]
        for doc_id, p in self.db.all_paths():
            k = path_key(p)
            if k in allowed_files or any(k.startswith(pre) for pre in folder_prefixes):
                continue
            self.db.remove_document(doc_id)
            summary.removed += 1
        plan: List[Tuple[str, List[str]]] = []
        for folder in folders:
            if os.path.isdir(folder):
                plan.append((folder, self.list_folder(folder, cancel)))
        total = sum(len(f) for _d, f in plan) + len(files)
        done = 0
        for folder, listed in plan:
            if cancel is not None and cancel.is_set():
                summary.cancelled = True
                return summary
            on_disk = {path_key(p) for p in listed}
            for _doc_id, p in self.db.paths_under(folder):
                if path_key(p) not in on_disk and self._missing(p):
                    self.db.remove_path(p)
                    summary.removed += 1
            for p in listed:
                if cancel is not None and cancel.is_set():
                    summary.cancelled = True
                    return summary
                if progress:
                    progress(done, total, os.path.basename(p))
                self._count(summary, self._safe_index(p), p)
                summary.total += 1
                done += 1
        for f in files:
            if cancel is not None and cancel.is_set():
                summary.cancelled = True
                return summary
            if progress:
                progress(done, total, os.path.basename(f))
            self._count(summary, self._safe_index(f), f)
            summary.total += 1
            done += 1
        if progress:
            progress(total, total, "")
        return summary

    @staticmethod
    def _missing(path: str) -> bool:
        try:
            os.stat(path)
        except FileNotFoundError:
            return True
        except OSError:
            pass
        return False

    def index_paths(self, paths: Iterable[str], force: bool = False, cancel: Optional[threading.Event] = None,
                    progress: Optional[ProgressFn] = None) -> ScanSummary:
        summary = ScanSummary()
        excluded = self.excluded()
        paths = [p for p in paths if path_key(p) not in excluded]
        for i, p in enumerate(paths):
            if cancel is not None and cancel.is_set():
                summary.cancelled = True
                break
            if progress:
                progress(i, len(paths), os.path.basename(p))
            summary.total += 1
            self._count(summary, self._safe_index(p, force), p)
        return summary

    def _safe_index(self, path: str, force: bool = False) -> str:
        try:
            return self.index_file(path, force=force)
        except Exception:
            logger.exception("Indexing failed for %s", path)
            try:
                self.db.store_document(path, 0, 0.0, "", STATUS_ERROR, "internal_error")
            except Exception:
                logger.exception("Could not record failure for %s", path)
            return "problem"

    @staticmethod
    def _count(summary: ScanSummary, outcome: str, path: str) -> None:
        if outcome == "indexed":
            summary.indexed += 1
            summary.changed_paths.append(path)
        elif outcome == "unchanged":
            summary.unchanged += 1
        elif outcome == "removed":
            summary.removed += 1
        else:
            summary.problems += 1

    # ------------------------------------------------------------------ radar
    def check_draft_file(self, path: str, tolerance_pct: float) -> RadarResult:
        size = 0
        try:
            size = os.path.getsize(path)
        except OSError:
            pass
        result = self.parser.parse(path, max_bytes=self.max_file_mb() * 1024 * 1024, size_bytes=size)
        name = os.path.basename(path)
        if result.status != STATUS_OK:
            rr = RadarResult(name, path, 0, 0)
            rr.parse_status, rr.parse_message = result.status, result.message
            return rr
        claims = radar.extract_claims(result.chunks, doc_name=name, doc_path=path)
        return self._compare(claims, name, path, tolerance_pct, record=True)

    def check_draft_text(self, text: str, tolerance_pct: float, title: str) -> RadarResult:
        result = parse_text(text)
        if result.status != STATUS_OK:
            rr = RadarResult(title, "", 0, 0)
            rr.parse_status, rr.parse_message = result.status, result.message
            return rr
        claims = radar.extract_claims(result.chunks, doc_name=title)
        return self._compare(claims, title, "", tolerance_pct, record=True)

    def check_indexed_document(self, path: str, tolerance_pct: float) -> RadarResult:
        """Live alerts: compare a just-updated library file against the rest of the library."""
        claims = self.db.claims_for_path(path)
        return self._compare(claims, os.path.basename(path), path, tolerance_pct, record=False)

    def _compare(self, claims, name: str, path: str, tolerance_pct: float, record: bool) -> RadarResult:
        library = self.db.all_claims(exclude_path=path) if path else self.db.all_claims()
        rr = radar.check_draft(claims, library, tolerance_pct, self.db.dismissed_keys(), name, path)
        if record:
            self.db.add_check(name, path, len(rr.conflicts), len(rr.confirmed), len(rr.new_values))
        return rr
