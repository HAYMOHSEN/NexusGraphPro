"""Format parsers with input validation.

Every parser returns a :class:`ParseResult` and never raises for bad input. The functions
in this module are executed inside an isolated worker process (see ``safe_parse``) so a
hostile or pathological file can at worst time out; it cannot freeze or crash the app.
"""
from __future__ import annotations

import csv
import datetime as _dt
import hashlib
import io
import logging
import os
import re
import unicodedata
import zipfile
from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from .models import (
    STATUS_EMPTY,
    STATUS_ENCRYPTED,
    STATUS_ERROR,
    STATUS_INVALID,
    STATUS_OK,
    STATUS_TOO_LARGE,
    STATUS_UNSUPPORTED,
    DocumentChunk,
    ParseResult,
    TableRow,
)

logger = logging.getLogger(__name__)

SUPPORTED_EXTENSIONS = (".pdf", ".docx", ".xlsx", ".pptx", ".md", ".markdown", ".txt", ".csv")
OOXML_EXTENSIONS = (".docx", ".xlsx", ".pptx")

DEFAULT_MAX_BYTES = 100 * 1024 * 1024
MAX_TEXT_BYTES = 64 * 1024 * 1024  # plain text / csv files
MAX_ZIP_ENTRIES = 20_000
MAX_ZIP_TOTAL = 1536 * 1024 * 1024  # 1.5 GB uncompressed
MAX_ZIP_RATIO = 250
MAX_PDF_PAGES = 5_000
MAX_SHEET_ROWS = 200_000
MAX_SHEET_COLS = 120
MAX_TOTAL_CHARS = 40_000_000
CHUNK_CHARS = 1_600
TABLE_ROWS_PER_CHUNK = 40


class _Budget:
    """Caps the amount of text extracted from one document."""

    def __init__(self, limit: int = MAX_TOTAL_CHARS):
        self.left = limit
        self.truncated = False

    def take(self, text: str) -> str:
        if self.left <= 0:
            self.truncated = True
            return ""
        if len(text) > self.left:
            self.truncated = True
            text = text[: self.left]
        self.left -= len(text)
        return text


def compute_file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def is_supported(path: Path | str) -> bool:
    name = os.path.basename(str(path))
    if name.startswith("~$") or name.startswith(".~lock") or name.startswith("._"):
        return False
    return os.path.splitext(name)[1].lower() in SUPPORTED_EXTENSIONS


def _clean(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = text.replace("\x00", "").replace("‏", "").replace("‎", "")
    return text


# --------------------------------------------------------------------------- validation
def _check_zip(path: Path) -> Optional[ParseResult]:
    """Reject archives that are not valid OOXML containers or that look like zip bombs."""
    try:
        with open(path, "rb") as f:
            if f.read(4) != b"PK\x03\x04":
                return ParseResult(STATUS_INVALID, message="not_ooxml")
        with zipfile.ZipFile(path) as zf:
            infos = zf.infolist()
            if len(infos) > MAX_ZIP_ENTRIES:
                return ParseResult(STATUS_INVALID, message="zip_too_many_entries")
            total = 0
            names = set()
            for info in infos:
                names.add(info.filename)
                total += info.file_size
                if info.file_size > 64 * 1024 * 1024 and info.compress_size > 0:
                    if info.file_size / info.compress_size > MAX_ZIP_RATIO:
                        return ParseResult(STATUS_INVALID, message="zip_bomb")
            if total > MAX_ZIP_TOTAL:
                return ParseResult(STATUS_TOO_LARGE, message="zip_uncompressed_too_large")
            if "[Content_Types].xml" not in names:
                if "EncryptedPackage" in names or "EncryptionInfo" in names:
                    return ParseResult(STATUS_ENCRYPTED, message="password_protected")
                return ParseResult(STATUS_INVALID, message="not_ooxml")
    except zipfile.BadZipFile:
        return ParseResult(STATUS_INVALID, message="damaged_file")
    except OSError as exc:
        return ParseResult(STATUS_ERROR, message=f"read_error: {exc.strerror or exc}")
    return None


def _is_ole_encrypted(path: Path) -> bool:
    """Password-protected OOXML files are stored as OLE compound files, not zips."""
    try:
        with open(path, "rb") as f:
            return f.read(8) == b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1"
    except OSError:
        return False


# --------------------------------------------------------------------------- text decoding
def decode_bytes(data: bytes) -> Optional[str]:
    """Decode text with BOM detection, UTF-8, Windows Arabic (cp1256) and cp1252 fallbacks.

    Returns None when the content looks binary.
    """
    if data.startswith(b"\xef\xbb\xbf"):
        return data[3:].decode("utf-8", errors="replace")
    if data.startswith(b"\xff\xfe") or data.startswith(b"\xfe\xff"):
        return data.decode("utf-16", errors="replace")
    sample = data[:8192]
    if b"\x00" in sample:
        even_zero = sample[0::2].count(0)
        odd_zero = sample[1::2].count(0)
        half = max(1, len(sample) // 2)
        if odd_zero / half > 0.3 and even_zero / half < 0.05:
            return data.decode("utf-16-le", errors="replace")
        if even_zero / half > 0.3 and odd_zero / half < 0.05:
            return data.decode("utf-16-be", errors="replace")
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        pass
    try:
        txt = data.decode("cp1256")
        letters = [c for c in txt[:20000] if c.isalpha()]
        arabic = sum(1 for c in letters if "؀" <= c <= "ۿ")
        if letters and arabic / len(letters) > 0.15:
            return txt
    except UnicodeDecodeError:
        pass
    return data.decode("cp1252", errors="replace")


def _read_text_file(path: Path) -> Tuple[Optional[str], Optional[ParseResult]]:
    size = path.stat().st_size
    if size > MAX_TEXT_BYTES:
        return None, ParseResult(STATUS_TOO_LARGE, message="text_too_large")
    data = path.read_bytes()
    text = decode_bytes(data)
    if text is None:
        return None, ParseResult(STATUS_INVALID, message="binary_content")
    return _clean(text), None


# --------------------------------------------------------------------------- helpers
_ARABIC_RE = re.compile("[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]")
_NUMERIC_CELL = re.compile(r"^[\s$€£¥(+-]*\d[\d.,\s]*(?:%|[a-zA-Z؀-ۿ³²°/ ]{0,12})\)?$")


def _looks_like_header(cells: Sequence[str]) -> bool:
    filled = [c for c in cells if c.strip()]
    if len(filled) < 2:
        return False
    numeric = sum(1 for c in filled if _NUMERIC_CELL.match(c) and not re.fullmatch(r"(19|20)\d\d", c.strip()))
    return numeric == 0


def _dedupe_cells(cells: List[str]) -> List[str]:
    """Merged table cells are reported once per spanned column; collapse repeats."""
    out: List[str] = []
    for c in cells:
        if out and c and c == out[-1]:
            out.append("")
        else:
            out.append(c)
    return out


def _table_chunks(
    rows: List[TableRow], chunk_location, budget: _Budget, title: str = ""
) -> List[DocumentChunk]:
    chunks: List[DocumentChunk] = []
    for i in range(0, len(rows), TABLE_ROWS_PER_CHUNK):
        part = rows[i : i + TABLE_ROWS_PER_CHUNK]
        lines = []
        for r in part:
            line = " | ".join(c for c in r.cells if c)
            if line:
                lines.append((r.location, budget.take(line)))
        text = "\n".join(t for _l, t in lines if t)
        if text:
            chunks.append(DocumentChunk(location=chunk_location(i, part), text=text, title=title, lines=lines, rows=part))
    return chunks


def _line_chunks(lines: List[Tuple[int, str]], budget: _Budget, title_for=None) -> List[DocumentChunk]:
    """Group (line number, text) pairs into ~CHUNK_CHARS chunks; headings start new chunks."""
    chunks: List[DocumentChunk] = []
    buf: List[Tuple[int, str]] = []
    size = 0
    title = ""

    def flush():
        nonlocal buf, size
        if buf:
            first, last = buf[0][0], buf[-1][0]
            loc = f"line|{first}" if first == last else f"lines|{first}|{last}"
            chunks.append(
                DocumentChunk(
                    location=loc,
                    text="\n".join(t for _n, t in buf),
                    title=title,
                    lines=[(f"line|{n}", t) for n, t in buf],
                )
            )
        buf, size = [], 0

    for num, text in lines:
        heading = title_for(text) if title_for else None
        if heading is not None:
            flush()
            title = heading
        text = budget.take(text)
        if not text:
            break
        buf.append((num, text))
        size += len(text)
        if size >= CHUNK_CHARS:
            flush()
    flush()
    return chunks


# --------------------------------------------------------------------------- formats
def _parse_plain(path: Path, budget: _Budget, markdown: bool) -> ParseResult:
    text, err = _read_text_file(path)
    if err:
        return err
    assert text is not None
    lines = [(i, ln.rstrip()) for i, ln in enumerate(text.splitlines(), start=1) if ln.strip()]
    if not lines:
        return ParseResult(STATUS_EMPTY, message="no_text")

    def md_heading(t: str) -> Optional[str]:
        m = re.match(r"^\s{0,3}#{1,6}\s+(.+?)\s*#*\s*$", t)
        return m.group(1).strip() if m else None

    chunks = _line_chunks(lines, budget, md_heading if markdown else None)
    if markdown:
        _attach_markdown_tables(chunks)
    return ParseResult(STATUS_OK, chunks, "truncated" if budget.truncated else "")


def _attach_markdown_tables(chunks: List[DocumentChunk]) -> None:
    for ch in chunks:
        headers: Optional[List[str]] = None
        for loc, line in ch.lines:
            s = line.strip()
            if not (s.startswith("|") and s.endswith("|") and s.count("|") >= 3):
                headers = None if not s.startswith("|") else headers
                continue
            cells = [c.strip() for c in s.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            if headers is None and _looks_like_header(cells):
                headers = cells
                continue
            ch.rows.append(TableRow(location=loc, cells=cells, headers=headers))


def _parse_csv(path: Path, budget: _Budget) -> ParseResult:
    text, err = _read_text_file(path)
    if err:
        return err
    assert text is not None
    if not text.strip():
        return ParseResult(STATUS_EMPTY, message="no_text")
    try:
        dialect = csv.Sniffer().sniff(text[:20000], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel
    rows: List[TableRow] = []
    headers: Optional[List[str]] = None
    try:
        reader = csv.reader(io.StringIO(text), dialect)
        for r_idx, raw in enumerate(reader, start=1):
            if r_idx > MAX_SHEET_ROWS:
                budget.truncated = True
                break
            cells = [c.strip() for c in raw[:MAX_SHEET_COLS]]
            if not any(cells):
                continue
            if headers is None and not rows and _looks_like_header(cells):
                headers = cells
                rows.append(TableRow(location=f"row|{r_idx}", cells=cells, headers=None))
                continue
            rows.append(TableRow(location=f"row|{r_idx}", cells=cells, headers=headers))
    except csv.Error as exc:
        return ParseResult(STATUS_INVALID, message=f"csv_error: {exc}")
    if not rows:
        return ParseResult(STATUS_EMPTY, message="no_text")

    def loc(i, part):
        a = part[0].location.split("|")[1]
        b = part[-1].location.split("|")[1]
        return f"rows|{a}|{b}"

    return ParseResult(STATUS_OK, _table_chunks(rows, loc, budget), "truncated" if budget.truncated else "")


def _parse_pdf(path: Path, budget: _Budget) -> ParseResult:
    with open(path, "rb") as f:
        head = f.read(1024)
    if b"%PDF" not in head:
        return ParseResult(STATUS_INVALID, message="not_pdf")
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    try:
        reader = PdfReader(str(path), strict=False)
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    return ParseResult(STATUS_ENCRYPTED, message="password_protected")
            except Exception:
                return ParseResult(STATUS_ENCRYPTED, message="password_protected")
        n_pages = len(reader.pages)
    except PdfReadError:
        return ParseResult(STATUS_INVALID, message="damaged_file")

    chunks: List[DocumentChunk] = []
    failed_pages = 0
    pdfium_doc = None
    pdfium_failed = False
    for idx in range(min(n_pages, MAX_PDF_PAGES)):
        try:
            raw = reader.pages[idx].extract_text() or ""
        except Exception as exc:  # a single broken page must not lose the whole file
            failed_pages += 1
            logger.debug("PDF page %s of %s failed: %s", idx + 1, path, exc)
            continue
        if _ARABIC_RE.search(raw) and not pdfium_failed:
            # pypdf returns many Arabic PDFs in visual (reversed) order or as presentation forms;
            # PDFium extracts them in logical order.
            try:
                if pdfium_doc is None:
                    import pypdfium2 as pdfium

                    pdfium_doc = pdfium.PdfDocument(str(path))
                alt = pdfium_doc[idx].get_textpage().get_text_range() or ""
                if alt.strip():
                    raw = alt.replace("\r\n", "\n").replace("\r", "\n")
            except Exception as exc:
                pdfium_failed = True
                logger.debug("PDFium fallback unavailable for %s: %s", path, exc)
        txt = budget.take(_clean(raw).strip())
        if not txt:
            continue
        loc = f"page|{idx + 1}"
        lines = [(loc, ln.strip()) for ln in txt.splitlines() if ln.strip()]
        chunks.append(DocumentChunk(location=loc, text=txt, lines=lines))
        if budget.truncated:
            break
    if pdfium_doc is not None:
        try:
            pdfium_doc.close()
        except Exception:
            pass
    if not chunks:
        return ParseResult(STATUS_EMPTY, message="no_text_layer")
    msg = ""
    if n_pages > MAX_PDF_PAGES or budget.truncated:
        msg = "truncated"
    elif failed_pages:
        msg = f"pages_skipped:{failed_pages}"
    return ParseResult(STATUS_OK, chunks, msg)


def _iter_docx_blocks(doc) -> Iterable:
    if hasattr(doc, "iter_inner_content"):
        yield from doc.iter_inner_content()
    else:  # pragma: no cover - old python-docx
        yield from doc.paragraphs
        yield from doc.tables


def _parse_docx(path: Path, budget: _Budget) -> ParseResult:
    import docx
    from docx.table import Table

    doc = docx.Document(str(path))
    chunks: List[DocumentChunk] = []
    buf: List[Tuple[int, str]] = []
    size = 0
    title = ""
    para_no = 0
    table_no = 0

    def flush():
        nonlocal buf, size
        if buf:
            a, b = buf[0][0], buf[-1][0]
            loc = f"para|{a}" if a == b else f"paras|{a}|{b}"
            chunks.append(
                DocumentChunk(
                    location=loc,
                    text="\n".join(t for _n, t in buf),
                    title=title,
                    lines=[(f"para|{n}", t) for n, t in buf],
                )
            )
        buf, size = [], 0

    for block in _iter_docx_blocks(doc):
        if budget.truncated:
            break
        if isinstance(block, Table):
            flush()
            table_no += 1
            rows: List[TableRow] = []
            headers: Optional[List[str]] = None
            for r_idx, row in enumerate(block.rows, start=1):
                try:
                    cells = _dedupe_cells([_clean(c.text).strip().replace("\n", " ") for c in row.cells][:MAX_SHEET_COLS])
                except Exception:  # malformed merged cells
                    continue
                if not any(cells):
                    continue
                if r_idx == 1 and _looks_like_header(cells):
                    headers = cells
                rows.append(TableRow(location=f"table|{table_no}|row|{r_idx}", cells=cells, headers=headers if r_idx > 1 else None))
            t_no = table_no
            chunks.extend(_table_chunks(rows, lambda i, part, t_no=t_no: f"table|{t_no}", budget, title))
            continue
        text = _clean(block.text).strip()
        if not text:
            continue
        para_no += 1
        style = ""
        try:
            style = (block.style.name or "") if block.style is not None else ""
        except Exception:
            style = ""
        if style.lower().startswith(("heading", "title")) and len(text) < 200:
            flush()
            title = text
        text = budget.take(text)
        if not text:
            break
        buf.append((para_no, text))
        size += len(text)
        if size >= CHUNK_CHARS:
            flush()
    flush()
    if not chunks:
        return ParseResult(STATUS_EMPTY, message="no_text")
    return ParseResult(STATUS_OK, chunks, "truncated" if budget.truncated else "")


def _format_cell(cell) -> str:
    v = getattr(cell, "value", None)
    if v is None:
        return ""
    if isinstance(v, bool):
        return "TRUE" if v else "FALSE"
    if isinstance(v, (_dt.datetime, _dt.date)):
        return v.date().isoformat() if isinstance(v, _dt.datetime) else v.isoformat()
    if isinstance(v, (int, float)):
        fmt = str(getattr(cell, "number_format", "") or "")
        if "%" in fmt:
            return f"{round(v * 100, 6):g}%"
        num = f"{v:.10g}" if isinstance(v, float) else str(v)
        if "e" in num.lower() and abs(v) < 1e15:
            num = f"{v:f}".rstrip("0").rstrip(".")
        if "," in fmt and abs(v) >= 1000:
            num = f"{int(v):,}" if float(v).is_integer() else f"{v:,.10g}"
        for sym in ("$", "€", "£", "¥"):
            if sym in fmt:
                return f"{sym}{num}"
        return num
    return _clean(str(v)).strip().replace("\n", " ")


def _parse_xlsx(path: Path, budget: _Budget) -> ParseResult:
    import openpyxl

    wb = openpyxl.load_workbook(str(path), read_only=True, data_only=True)
    chunks: List[DocumentChunk] = []
    try:
        for ws in wb.worksheets:
            sheet = str(ws.title).replace("|", "¦")
            rows: List[TableRow] = []
            headers: Optional[List[str]] = None
            for r_idx, row in enumerate(ws.iter_rows(max_col=MAX_SHEET_COLS), start=1):
                if r_idx > MAX_SHEET_ROWS:
                    budget.truncated = True
                    break
                cells = [_format_cell(c) for c in row]
                while cells and not cells[-1]:
                    cells.pop()
                if not any(cells):
                    continue
                if headers is None and not rows and _looks_like_header(cells):
                    headers = cells
                    rows.append(TableRow(location=f"sheet|{sheet}|row|{r_idx}", cells=cells, headers=None))
                    continue
                rows.append(TableRow(location=f"sheet|{sheet}|row|{r_idx}", cells=cells, headers=headers))

            def loc(i, part, sheet=sheet):
                a = part[0].location.rsplit("|", 1)[1]
                b = part[-1].location.rsplit("|", 1)[1]
                return f"sheet|{sheet}|rows|{a}|{b}"

            chunks.extend(_table_chunks(rows, loc, budget, title=str(ws.title)))
            if budget.truncated:
                break
    finally:
        wb.close()
    if not chunks:
        return ParseResult(STATUS_EMPTY, message="no_text")
    return ParseResult(STATUS_OK, chunks, "truncated" if budget.truncated else "")


def _pptx_shape_texts(shapes, out_lines: List[str], out_rows: List[List[str]]) -> None:
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for shape in shapes:
        try:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                _pptx_shape_texts(shape.shapes, out_lines, out_rows)
                continue
            if getattr(shape, "has_table", False) and shape.has_table:
                for row in shape.table.rows:
                    cells = [_clean(c.text).strip().replace("\n", " ") for c in row.cells]
                    if any(cells):
                        out_rows.append(cells)
                continue
            if getattr(shape, "has_text_frame", False) and shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    raw = para.text if hasattr(para, "text") else "".join(r.text for r in para.runs)
                    t = _clean(raw or "").strip()
                    if t:
                        out_lines.append(t)
        except Exception:  # unusual shapes (OLE, broken charts) are skipped
            continue


def _parse_pptx(path: Path, budget: _Budget) -> ParseResult:
    from pptx import Presentation

    prs = Presentation(str(path))
    chunks: List[DocumentChunk] = []
    for idx, slide in enumerate(prs.slides, start=1):
        lines: List[str] = []
        rows: List[List[str]] = []
        _pptx_shape_texts(slide.shapes, lines, rows)
        title = ""
        try:
            if slide.shapes.title is not None and slide.shapes.title.has_text_frame:
                title = _clean(slide.shapes.title.text_frame.text).strip()
        except Exception:
            title = ""
        loc = f"slide|{idx}"
        table_rows: List[TableRow] = []
        headers: Optional[List[str]] = None
        for r_i, cells in enumerate(rows):
            if r_i == 0 and _looks_like_header(cells):
                headers = cells
                continue
            table_rows.append(TableRow(location=loc, cells=cells, headers=headers))
        all_lines = lines + [" | ".join(c for c in r if c) for r in rows]
        text = budget.take("\n".join(all_lines))
        if text:
            chunks.append(
                DocumentChunk(location=loc, text=text, title=title, lines=[(loc, ln) for ln in lines], rows=table_rows)
            )
        try:
            if slide.has_notes_slide:
                notes = _clean(slide.notes_slide.notes_text_frame.text or "").strip()
                notes = budget.take(notes)
                if notes:
                    nloc = f"notes|{idx}"
                    chunks.append(
                        DocumentChunk(
                            location=nloc,
                            text=notes,
                            title=title,
                            lines=[(nloc, ln.strip()) for ln in notes.splitlines() if ln.strip()],
                        )
                    )
        except Exception:
            pass
        if budget.truncated:
            break
    if not chunks:
        return ParseResult(STATUS_EMPTY, message="no_text")
    return ParseResult(STATUS_OK, chunks, "truncated" if budget.truncated else "")


# --------------------------------------------------------------------------- entry points
def parse_file(path_str: str, max_bytes: int = DEFAULT_MAX_BYTES) -> ParseResult:
    """Parse any supported file. Never raises for bad input."""
    path = Path(path_str)
    ext = path.suffix.lower()
    try:
        if not path.is_file():
            return ParseResult(STATUS_ERROR, message="not_found")
        if ext not in SUPPORTED_EXTENSIONS:
            return ParseResult(STATUS_UNSUPPORTED, message="unsupported_format")
        size = path.stat().st_size
        if size == 0:
            return ParseResult(STATUS_EMPTY, message="empty_file")
        if size > max_bytes:
            return ParseResult(STATUS_TOO_LARGE, message="file_too_large")
        budget = _Budget()
        if ext in OOXML_EXTENSIONS:
            if _is_ole_encrypted(path):
                return ParseResult(STATUS_ENCRYPTED, message="password_protected")
            problem = _check_zip(path)
            if problem:
                return problem
            if ext == ".docx":
                return _parse_docx(path, budget)
            if ext == ".xlsx":
                return _parse_xlsx(path, budget)
            return _parse_pptx(path, budget)
        if ext == ".pdf":
            return _parse_pdf(path, budget)
        if ext == ".csv":
            return _parse_csv(path, budget)
        return _parse_plain(path, budget, markdown=ext in (".md", ".markdown"))
    except MemoryError:
        return ParseResult(STATUS_TOO_LARGE, message="out_of_memory")
    except PermissionError:
        return ParseResult(STATUS_ERROR, message="permission_denied")
    except (zipfile.BadZipFile, KeyError, ValueError, TypeError, AttributeError, IndexError) as exc:
        logger.info("Invalid %s file %s: %s", ext, path, exc)
        return ParseResult(STATUS_INVALID, message="damaged_file")
    except OSError as exc:
        return ParseResult(STATUS_ERROR, message=f"read_error: {exc.strerror or exc}")
    except Exception as exc:  # lxml.etree.XMLSyntaxError and friends
        name = type(exc).__name__
        if "XML" in name or "Syntax" in name or "Pdf" in name:
            return ParseResult(STATUS_INVALID, message="damaged_file")
        logger.exception("Unexpected parser failure for %s", path)
        return ParseResult(STATUS_ERROR, message=f"{name}: {str(exc)[:160]}")


def parse_text(text: str) -> ParseResult:
    """Parse pasted text (used by the radar's "Paste text" option)."""
    text = _clean(text)
    lines = [(i, ln.rstrip()) for i, ln in enumerate(text.splitlines(), start=1) if ln.strip()]
    if not lines:
        return ParseResult(STATUS_EMPTY, message="no_text")
    chunks = _line_chunks(lines, _Budget())
    _attach_markdown_tables(chunks)
    return ParseResult(STATUS_OK, chunks)
