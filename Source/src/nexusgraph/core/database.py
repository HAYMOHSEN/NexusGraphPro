"""Local SQLite library index (schema v2).

* WAL journal + one connection per thread: the background indexer writes while the UI reads.
* Every document update is a single transaction, so an interrupted indexing run never
  leaves half-written data.
* A damaged database file is moved aside and rebuilt automatically (the index is derived
  data; the user's documents are never touched).
"""
from __future__ import annotations

import logging
import os
import sqlite3
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

from .models import (
    PROBLEM_STATUSES,
    STATUS_OK,
    DocumentChunk,
    DocumentInfo,
    QuantitativeClaim,
)

logger = logging.getLogger(__name__)

SCHEMA_VERSION = 2

_SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS documents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    path TEXT NOT NULL,
    path_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    ext TEXT NOT NULL,
    size INTEGER NOT NULL DEFAULT 0,
    mtime REAL NOT NULL DEFAULT 0,
    file_hash TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'ok',
    message TEXT NOT NULL DEFAULT '',
    indexed_at TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    claim_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_documents_hash ON documents(file_hash);
CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    ord INTEGER NOT NULL,
    location TEXT NOT NULL,
    title TEXT NOT NULL DEFAULT '',
    text TEXT NOT NULL,
    token_count INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_chunks_doc ON chunks(doc_id);
CREATE TABLE IF NOT EXISTS vocab (
    id INTEGER PRIMARY KEY,
    term TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS postings (
    term_id INTEGER NOT NULL,
    chunk_id INTEGER NOT NULL REFERENCES chunks(id) ON DELETE CASCADE,
    tf INTEGER NOT NULL,
    PRIMARY KEY (term_id, chunk_id)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS idx_postings_chunk ON postings(chunk_id);
CREATE TABLE IF NOT EXISTS doc_concepts (
    doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    concept_key TEXT NOT NULL,
    label TEXT NOT NULL,
    freq INTEGER NOT NULL DEFAULT 1
);
CREATE INDEX IF NOT EXISTS idx_concepts_doc ON doc_concepts(doc_id);
CREATE INDEX IF NOT EXISTS idx_concepts_key ON doc_concepts(concept_key);
CREATE TABLE IF NOT EXISTS claims (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    concept_key TEXT NOT NULL,
    concept_label TEXT NOT NULL,
    value REAL NOT NULL,
    unit TEXT NOT NULL,
    dim TEXT NOT NULL,
    base_value REAL NOT NULL,
    value_text TEXT NOT NULL,
    location TEXT NOT NULL,
    snippet TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_claims_doc ON claims(doc_id);
CREATE INDEX IF NOT EXISTS idx_claims_key ON claims(concept_key);
CREATE TABLE IF NOT EXISTS dismissed (
    key TEXT PRIMARY KEY,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS radar_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    draft_name TEXT NOT NULL,
    draft_path TEXT NOT NULL,
    checked_at TEXT NOT NULL,
    conflicts INTEGER NOT NULL,
    confirmed INTEGER NOT NULL,
    new_values INTEGER NOT NULL
);
"""


def path_key(path: str) -> str:
    """Case/sep-normalised absolute path used for identity (Windows paths are case-insensitive)."""
    return os.path.normcase(os.path.abspath(path))


def now_str() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class DatabaseUnavailable(RuntimeError):
    pass


class LibraryDB:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self._local = threading.local()
        self._all_conns: List[sqlite3.Connection] = []
        self._conns_lock = threading.Lock()
        self._vocab_cache: Dict[str, int] = {}
        self.recovered = False
        self._shut_down = False
        self._open()

    # ------------------------------------------------------------------ connections
    def _new_conn(self) -> sqlite3.Connection:
        # Each connection is only used by the thread that created it (thread-local), but
        # check_same_thread=False lets shutdown close connections opened by worker threads.
        conn = sqlite3.connect(str(self.db_path), timeout=10.0, isolation_level=None, check_same_thread=False)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            conn.execute("PRAGMA busy_timeout = 10000")
            conn.execute("PRAGMA synchronous = NORMAL")
            conn.execute("PRAGMA temp_store = MEMORY")
        except BaseException:
            conn.close()
            raise
        with self._conns_lock:
            self._all_conns.append(conn)
        return conn

    @property
    def conn(self) -> sqlite3.Connection:
        if self._shut_down:
            raise DatabaseUnavailable("The library database is closed (the app is shutting down).")
        c = getattr(self._local, "conn", None)
        if c is None:
            c = self._new_conn()
            self._local.conn = c
        return c

    def shutdown(self) -> None:
        """Close every connection for good (app exit)."""
        self._shut_down = True
        self.close_all()

    def close_all(self) -> None:
        with self._conns_lock:
            conns, self._all_conns = self._all_conns, []
        for c in conns:
            try:
                c.close()
            except Exception:
                pass
        self._local = threading.local()

    def _open(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._init_schema()
        except sqlite3.DatabaseError as exc:
            if getattr(exc, "sqlite_errorcode", 0) & 0xff not in (sqlite3.SQLITE_CORRUPT, sqlite3.SQLITE_NOTADB):
                self.close_all()
                raise
            logger.error("Library database is damaged (%s); rebuilding", exc)
            self._recover()

    def _init_schema(self) -> None:
        c = self.conn
        c.execute("PRAGMA journal_mode = WAL")
        c.execute("SELECT count(*) FROM sqlite_master").fetchone()
        tables = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "documents" in tables:
            cols = {r[1] for r in c.execute("PRAGMA table_info(documents)")}
            if "path_key" not in cols:  # 1.x schema: derived data, drop and rebuild
                logger.info("Upgrading 1.x index schema")
                for t in ("claims", "doc_concepts", "chunks", "documents"):
                    c.execute(f"DROP TABLE IF EXISTS {t}")
        c.executescript(_SCHEMA)
        c.execute("INSERT OR REPLACE INTO meta(key, value) VALUES ('schema_version', ?)", (str(SCHEMA_VERSION),))
        c.commit()

    def _recover(self) -> None:
        self.close_all()
        stamp = time.time_ns()
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(self.db_path) + suffix)
            if p.exists():
                p.rename(self.db_path.with_name(f"{self.db_path.stem}.damaged-{stamp}.db{suffix}"))
        self.recovered = True
        self._vocab_cache.clear()
        self._init_schema()

    def check_integrity(self) -> bool:
        try:
            row = self.conn.execute("PRAGMA quick_check").fetchone()
            return bool(row) and row[0] == "ok"
        except sqlite3.DatabaseError:
            return False

    def rebuild_empty(self) -> None:
        """Delete the index file and start empty (used by "Rebuild index")."""
        self.close_all()
        for suffix in ("", "-wal", "-shm"):
            p = Path(str(self.db_path) + suffix)
            try:
                if p.exists():
                    p.unlink()
            except OSError:
                logger.exception("Could not delete %s", p)
        self._vocab_cache.clear()
        self._init_schema()

    # ------------------------------------------------------------------ meta
    def get_meta(self, key: str, default: str = "") -> str:
        row = self.conn.execute("SELECT value FROM meta WHERE key=?", (key,)).fetchone()
        return row[0] if row else default

    def set_meta(self, key: str, value: str) -> None:
        c = self.conn
        c.execute("INSERT OR REPLACE INTO meta(key, value) VALUES (?, ?)", (key, value))
        c.commit()

    # ------------------------------------------------------------------ vocabulary
    def _term_ids_for_write(self, terms: Iterable[str]) -> Dict[str, int]:
        c = self.conn
        missing = [t for t in set(terms) if t not in self._vocab_cache]
        if missing:
            for i in range(0, len(missing), 500):
                part = missing[i : i + 500]
                c.executemany("INSERT OR IGNORE INTO vocab(term) VALUES (?)", [(t,) for t in part])
                q = "SELECT term, id FROM vocab WHERE term IN (%s)" % ",".join("?" * len(part))
                for term, tid in c.execute(q, part):
                    self._vocab_cache[term] = tid
        return self._vocab_cache

    def lookup_terms(self, terms: Sequence[str]) -> Dict[str, int]:
        if not terms:
            return {}
        q = "SELECT term, id FROM vocab WHERE term IN (%s)" % ",".join("?" * len(terms))
        return {t: i for t, i in self.conn.execute(q, list(terms))}

    def prefix_terms(self, prefix: str, limit: int = 25) -> Dict[str, int]:
        hi = prefix[:-1] + chr(ord(prefix[-1]) + 1)
        rows = self.conn.execute(
            "SELECT term, id FROM vocab WHERE term >= ? AND term < ? AND term != ? LIMIT ?",
            (prefix, hi, prefix, limit),
        ).fetchall()
        return {t: i for t, i in rows}

    def postings(self, term_id: int) -> List[Tuple[int, int]]:
        return self.conn.execute("SELECT chunk_id, tf FROM postings WHERE term_id=?", (term_id,)).fetchall()

    def corpus_stats(self) -> Tuple[int, float]:
        row = self.conn.execute("SELECT count(*), avg(token_count) FROM chunks").fetchone()
        return int(row[0] or 0), float(row[1] or 0.0)

    def chunk_lengths(self, chunk_ids: Sequence[int]) -> Dict[int, int]:
        out: Dict[int, int] = {}
        ids = list(chunk_ids)
        for i in range(0, len(ids), 900):
            part = ids[i : i + 900]
            q = "SELECT id, token_count FROM chunks WHERE id IN (%s)" % ",".join("?" * len(part))
            out.update({cid: n for cid, n in self.conn.execute(q, part)})
        return out

    def chunk_details(self, chunk_ids: Sequence[int]) -> Dict[int, tuple]:
        """id -> (doc_id, doc_name, doc_path, ext, file_hash, location, title, text)."""
        out: Dict[int, tuple] = {}
        ids = list(chunk_ids)
        for i in range(0, len(ids), 900):
            part = ids[i : i + 900]
            q = (
                "SELECT c.id, d.id, d.name, d.path, d.ext, d.file_hash, c.location, c.title, c.text "
                "FROM chunks c JOIN documents d ON d.id = c.doc_id WHERE c.id IN (%s)" % ",".join("?" * len(part))
            )
            for row in self.conn.execute(q, part):
                out[row[0]] = row[1:]
        return out

    # ------------------------------------------------------------------ documents (write)
    def get_document_state(self, path: str) -> Optional[Tuple[int, int, float, str, str]]:
        """(id, size, mtime, file_hash, status) for a path, or None."""
        return self.conn.execute(
            "SELECT id, size, mtime, file_hash, status FROM documents WHERE path_key=?", (path_key(path),)
        ).fetchone()

    def store_document(
        self,
        path: str,
        size: int,
        mtime: float,
        file_hash: str,
        status: str,
        message: str,
        chunks: Sequence[DocumentChunk] = (),
        chunk_terms: Sequence[Dict[str, int]] = (),
        concepts: Sequence[Tuple[str, str, int]] = (),
        claims: Sequence[QuantitativeClaim] = (),
    ) -> int:
        """Insert or replace one document and all of its derived data atomically."""
        c = self.conn
        name = os.path.basename(path)
        ext = os.path.splitext(name)[1].lower()
        key = path_key(path)
        try:
            c.execute("BEGIN IMMEDIATE")
            row = c.execute("SELECT id FROM documents WHERE path_key=?", (key,)).fetchone()
            if row:
                doc_id = int(row[0])
                c.execute("DELETE FROM chunks WHERE doc_id=?", (doc_id,))
                c.execute("DELETE FROM claims WHERE doc_id=?", (doc_id,))
                c.execute("DELETE FROM doc_concepts WHERE doc_id=?", (doc_id,))
                c.execute(
                    "UPDATE documents SET path=?, name=?, ext=?, size=?, mtime=?, file_hash=?, status=?, message=?,"
                    " indexed_at=?, chunk_count=?, claim_count=? WHERE id=?",
                    (path, name, ext, size, mtime, file_hash, status, message, now_str(), len(chunks), len(claims), doc_id),
                )
            else:
                cur = c.execute(
                    "INSERT INTO documents(path, path_key, name, ext, size, mtime, file_hash, status, message,"
                    " indexed_at, chunk_count, claim_count) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                    (path, key, name, ext, size, mtime, file_hash, status, message, now_str(), len(chunks), len(claims)),
                )
                doc_id = int(cur.lastrowid)
            if chunks:
                all_terms: Set[str] = set()
                for terms in chunk_terms:
                    all_terms.update(terms)
                vocab = self._term_ids_for_write(all_terms)
                for ordinal, (ch, terms) in enumerate(zip(chunks, chunk_terms)):
                    cur = c.execute(
                        "INSERT INTO chunks(doc_id, ord, location, title, text, token_count) VALUES (?,?,?,?,?,?)",
                        (doc_id, ordinal, ch.location, ch.title[:300], ch.text, sum(terms.values())),
                    )
                    chunk_id = cur.lastrowid
                    c.executemany(
                        "INSERT INTO postings(term_id, chunk_id, tf) VALUES (?,?,?)",
                        [(vocab[t], chunk_id, tf) for t, tf in terms.items()],
                    )
            if concepts:
                c.executemany(
                    "INSERT INTO doc_concepts(doc_id, concept_key, label, freq) VALUES (?,?,?,?)",
                    [(doc_id, k, lbl[:120], f) for k, lbl, f in concepts],
                )
            if claims:
                c.executemany(
                    "INSERT INTO claims(doc_id, concept_key, concept_label, value, unit, dim, base_value, value_text,"
                    " location, snippet) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    [
                        (doc_id, cl.concept_key, cl.concept[:160], cl.value, cl.unit, cl.dim, cl.base_value,
                         cl.value_text[:60], cl.location, cl.snippet[:240])
                        for cl in claims
                    ],
                )
            c.commit()
            return doc_id
        except BaseException:
            c.rollback()
            self._vocab_cache.clear()  # ids inserted in the rolled back transaction are gone
            raise

    def touch_document(self, doc_id: int, mtime: float, size: int) -> None:
        c = self.conn
        c.execute("UPDATE documents SET mtime=?, size=? WHERE id=?", (mtime, size, doc_id))
        c.commit()

    def remove_document(self, doc_id: int) -> None:
        c = self.conn
        c.execute("DELETE FROM documents WHERE id=?", (doc_id,))
        c.commit()

    def remove_path(self, path: str) -> int:
        c = self.conn
        cur = c.execute("DELETE FROM documents WHERE path_key=?", (path_key(path),))
        c.commit()
        return cur.rowcount

    def remove_under(self, folder: str) -> int:
        prefix = path_key(folder).rstrip("\\/") + os.sep
        c = self.conn
        cur = c.execute("DELETE FROM documents WHERE substr(path_key, 1, ?) = ?", (len(prefix), prefix))
        c.commit()
        return cur.rowcount

    def paths_under(self, folder: str) -> List[Tuple[int, str]]:
        prefix = path_key(folder).rstrip("\\/") + os.sep
        return self.conn.execute(
            "SELECT id, path FROM documents WHERE substr(path_key, 1, ?) = ?", (len(prefix), prefix)
        ).fetchall()

    def all_paths(self) -> List[Tuple[int, str]]:
        return self.conn.execute("SELECT id, path FROM documents").fetchall()

    def clear_all(self) -> None:
        c = self.conn
        c.execute("BEGIN IMMEDIATE")
        c.execute("DELETE FROM documents")
        c.execute("DELETE FROM vocab")
        c.execute("DELETE FROM radar_history")
        c.commit()
        self._vocab_cache.clear()
        try:
            c.execute("VACUUM")
        except sqlite3.DatabaseError:
            pass

    # ------------------------------------------------------------------ documents (read)
    def list_documents(self) -> List[DocumentInfo]:
        rows = self.conn.execute(
            "SELECT id, name, path, ext, size, mtime, status, message, indexed_at, chunk_count, claim_count, file_hash "
            "FROM documents ORDER BY name COLLATE NOCASE"
        ).fetchall()
        docs = [DocumentInfo(*r) for r in rows]
        first_by_hash: Dict[str, DocumentInfo] = {}
        for d in sorted(docs, key=lambda d: d.id):
            if not d.file_hash or d.status != STATUS_OK:
                continue
            if d.file_hash in first_by_hash:
                d.duplicate_of = first_by_hash[d.file_hash].path
            else:
                first_by_hash[d.file_hash] = d
        return docs

    def get_document(self, doc_id: int) -> Optional[DocumentInfo]:
        row = self.conn.execute(
            "SELECT id, name, path, ext, size, mtime, status, message, indexed_at, chunk_count, claim_count, file_hash "
            "FROM documents WHERE id=?",
            (doc_id,),
        ).fetchone()
        return DocumentInfo(*row) if row else None

    def stats(self) -> Dict[str, int]:
        c = self.conn
        docs = c.execute("SELECT count(*) FROM documents").fetchone()[0]
        ok = c.execute("SELECT count(*) FROM documents WHERE status='ok'").fetchone()[0]
        chunks = c.execute("SELECT count(*) FROM chunks").fetchone()[0]
        claims = c.execute("SELECT count(*) FROM claims").fetchone()[0]
        return {"documents": int(docs), "indexed": int(ok), "problems": int(docs - ok), "passages": int(chunks),
                "facts": int(claims)}

    def recent_documents(self, limit: int = 6) -> List[DocumentInfo]:
        rows = self.conn.execute(
            "SELECT id, name, path, ext, size, mtime, status, message, indexed_at, chunk_count, claim_count, file_hash "
            "FROM documents ORDER BY indexed_at DESC, id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [DocumentInfo(*r) for r in rows]

    def problem_documents(self) -> List[DocumentInfo]:
        return [d for d in self.list_documents() if d.status in PROBLEM_STATUSES]

    def doc_concepts(self) -> List[Tuple[int, str, str, str, str, int]]:
        """(doc_id, doc_name, doc_path, concept_key, label, freq) for indexed documents."""
        return self.conn.execute(
            "SELECT d.id, d.name, d.path, dc.concept_key, dc.label, dc.freq "
            "FROM doc_concepts dc JOIN documents d ON d.id = dc.doc_id WHERE d.status='ok'"
        ).fetchall()

    def all_claims(self, exclude_path: str = "") -> List[QuantitativeClaim]:
        q = (
            "SELECT cl.concept_label, cl.value, cl.unit, cl.location, cl.snippet, d.name, d.path, cl.concept_key,"
            " cl.dim, cl.base_value, cl.value_text, d.mtime FROM claims cl JOIN documents d ON d.id = cl.doc_id"
        )
        if exclude_path:
            rows = self.conn.execute(q + " WHERE d.path_key != ?", (path_key(exclude_path),)).fetchall()
        else:
            rows = self.conn.execute(q).fetchall()
        return [QuantitativeClaim(*r) for r in rows]

    def claims_for_path(self, path: str) -> List[QuantitativeClaim]:
        q = (
            "SELECT cl.concept_label, cl.value, cl.unit, cl.location, cl.snippet, d.name, d.path, cl.concept_key,"
            " cl.dim, cl.base_value, cl.value_text, d.mtime FROM claims cl JOIN documents d ON d.id = cl.doc_id"
            " WHERE d.path_key = ?"
        )
        return [QuantitativeClaim(*r) for r in self.conn.execute(q, (path_key(path),))]

    def doc_ids_by_path(self) -> Dict[str, int]:
        return {p: i for i, p in self.conn.execute("SELECT id, path FROM documents")}

    def doc_top_concepts(self, doc_id: int, limit: int = 12) -> List[Tuple[str, int]]:
        return self.conn.execute(
            "SELECT label, freq FROM doc_concepts WHERE doc_id=? ORDER BY freq DESC LIMIT ?", (doc_id, limit)
        ).fetchall()

    def docs_with_concept(self, concept_key: str) -> List[Tuple[int, str, str, int]]:
        return self.conn.execute(
            "SELECT d.id, d.name, d.path, dc.freq FROM doc_concepts dc JOIN documents d ON d.id = dc.doc_id "
            "WHERE dc.concept_key=? ORDER BY dc.freq DESC",
            (concept_key,),
        ).fetchall()

    # ------------------------------------------------------------------ dismissals & history
    def dismissed_keys(self) -> Set[str]:
        return {r[0] for r in self.conn.execute("SELECT key FROM dismissed")}

    def dismiss(self, key: str) -> None:
        c = self.conn
        c.execute("INSERT OR REPLACE INTO dismissed(key, created_at) VALUES (?, ?)", (key, now_str()))
        c.commit()

    def clear_dismissed(self) -> int:
        c = self.conn
        cur = c.execute("DELETE FROM dismissed")
        c.commit()
        return cur.rowcount

    def add_check(self, draft_name: str, draft_path: str, conflicts: int, confirmed: int, new_values: int) -> None:
        c = self.conn
        c.execute(
            "INSERT INTO radar_history(draft_name, draft_path, checked_at, conflicts, confirmed, new_values)"
            " VALUES (?,?,?,?,?,?)",
            (draft_name, draft_path, now_str(), conflicts, confirmed, new_values),
        )
        c.execute("DELETE FROM radar_history WHERE id NOT IN (SELECT id FROM radar_history ORDER BY id DESC LIMIT 50)")
        c.commit()

    def recent_checks(self, limit: int = 5) -> List[Tuple[str, str, str, int, int, int]]:
        return self.conn.execute(
            "SELECT draft_name, draft_path, checked_at, conflicts, confirmed, new_values FROM radar_history "
            "ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
