"""Parsers: every supported format, plus hostile, damaged and unusual inputs."""
import os
import time
import zipfile

import pytest

from nexusgraph.core.models import (
    STATUS_EMPTY, STATUS_ENCRYPTED, STATUS_ERROR, STATUS_INVALID, STATUS_OK, STATUS_TIMEOUT, STATUS_TOO_LARGE,
    STATUS_UNSUPPORTED,
)
from nexusgraph.core.parser import decode_bytes, is_supported, parse_file, parse_text
from nexusgraph.core.safe_parse import ParserProcess

from conftest import SAMPLES

LIB = SAMPLES / "library"


@pytest.mark.parametrize("name,kinds", [
    ("Approved_Budget_2026.xlsx", {"sheet"}),
    ("Feasibility_Study.docx", {"para", "paras", "table"}),
    ("Board_Update.pptx", {"slide", "notes"}),
    ("Site_Assessment.pdf", {"page"}),
    ("ملخص_المشروع.md", {"line", "lines"}),
    ("Meeting_Notes_March.txt", {"line", "lines"}),
    ("Supplier_Quotes.csv", {"rows"}),
])
def test_every_format_parses_with_locations(name, kinds):
    r = parse_file(str(LIB / name))
    assert r.status == STATUS_OK, r.message
    assert r.chunks
    assert {c.location.split("|")[0] for c in r.chunks} <= kinds
    assert all(c.text.strip() for c in r.chunks)


def test_xlsx_percent_cells_are_rendered_as_percent():
    r = parse_file(str(LIB / "Approved_Budget_2026.xlsx"))
    text = "\n".join(c.text for c in r.chunks)
    assert "68.5%" in text and "9,600,000" in text


def test_docx_headings_become_titles():
    r = parse_file(str(LIB / "Feasibility_Study.docx"))
    assert {"Executive summary", "Technical design", "Economics"} <= {c.title for c in r.chunks}


def test_missing_unsupported_empty(tmp_path):
    assert parse_file(str(tmp_path / "nope.pdf")).message == "not_found"
    (tmp_path / "a.exe").write_bytes(b"MZ")
    assert parse_file(str(tmp_path / "a.exe")).status == STATUS_UNSUPPORTED
    (tmp_path / "e.txt").write_bytes(b"")
    assert parse_file(str(tmp_path / "e.txt")).status == STATUS_EMPTY
    (tmp_path / "w.txt").write_text("   \n\n  ")
    assert parse_file(str(tmp_path / "w.txt")).status == STATUS_EMPTY


def test_size_limit(tmp_path):
    p = tmp_path / "big.txt"
    p.write_text("word " * 50_000)
    assert parse_file(str(p), max_bytes=1000).status == STATUS_TOO_LARGE


@pytest.mark.parametrize("ext", [".docx", ".xlsx", ".pptx", ".pdf"])
def test_random_bytes_with_document_extension(tmp_path, ext):
    p = tmp_path / f"junk{ext}"
    p.write_bytes(os.urandom(4096))
    assert parse_file(str(p)).status in (STATUS_INVALID, STATUS_ENCRYPTED)


def test_binary_data_named_txt(tmp_path):
    p = tmp_path / "bin.txt"
    p.write_bytes(bytes(range(256)) * 40)
    assert parse_file(str(p)).status == STATUS_INVALID


def test_plain_zip_renamed_to_xlsx(tmp_path):
    p = tmp_path / "fake.xlsx"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("hello.txt", "hi")
    r = parse_file(str(p))
    assert r.status == STATUS_INVALID and r.message == "not_ooxml"


def test_zip_bomb_is_refused_without_extraction(tmp_path):
    p = tmp_path / "bomb.docx"
    with zipfile.ZipFile(p, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", b"\0" * (80 * 1024 * 1024))
    assert p.stat().st_size < 1024 * 1024
    t = time.time()
    r = parse_file(str(p))
    assert r.status == STATUS_INVALID and r.message == "zip_bomb"
    assert time.time() - t < 3


def test_password_protected_office_file(tmp_path):
    p = tmp_path / "locked.xlsx"
    p.write_bytes(b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 2000)
    assert parse_file(str(p)).status == STATUS_ENCRYPTED


def test_encrypted_pdf(tmp_path):
    from pypdf import PdfReader, PdfWriter

    w = PdfWriter()
    for page in PdfReader(str(LIB / "Site_Assessment.pdf")).pages:
        w.add_page(page)
    w.encrypt(user_password="secret", owner_password="owner")
    p = tmp_path / "locked.pdf"
    with open(p, "wb") as f:
        w.write(f)
    assert parse_file(str(p)).status == STATUS_ENCRYPTED


def test_truncated_docx(tmp_path):
    data = (LIB / "Feasibility_Study.docx").read_bytes()
    p = tmp_path / "cut.docx"
    p.write_bytes(data[: len(data) // 2])
    assert parse_file(str(p)).status == STATUS_INVALID


def test_xml_entity_expansion_is_not_resolved(tmp_path):
    bomb = (
        '<?xml version="1.0"?><!DOCTYPE lolz [<!ENTITY lol "lol"><!ENTITY lol2 "&lol;&lol;&lol;&lol;&lol;&lol;&lol;&lol;">'
        '<!ENTITY lol3 "&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;&lol2;">]>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>&lol3;</w:t>'
        "</w:r></w:p></w:body></w:document>"
    )
    src = zipfile.ZipFile(LIB / "Feasibility_Study.docx")
    p = tmp_path / "entities.docx"
    with zipfile.ZipFile(p, "w") as z:
        for item in src.infolist():
            data = bomb.encode() if item.filename == "word/document.xml" else src.read(item.filename)
            z.writestr(item, data)
    t = time.time()
    r = parse_file(str(p))
    assert time.time() - t < 5
    assert "lollollol" not in "".join(c.text for c in r.chunks)


@pytest.mark.parametrize("encoding", ["utf-8-sig", "utf-16", "cp1256"])
def test_text_encodings(tmp_path, encoding):
    p = tmp_path / f"t-{encoding}.txt"
    p.write_bytes("تبلغ القدرة الشمسية 12 ميغاواط\nSolar capacity: 12 MW".encode(encoding))
    r = parse_file(str(p))
    assert r.status == STATUS_OK
    assert "القدرة" in r.chunks[0].text


def test_decode_cp1252_fallback():
    assert decode_bytes("café 5 €".encode("cp1252")) == "café 5 €"


def test_temp_and_lock_files_are_skipped():
    assert not is_supported("~$Report.docx")
    assert not is_supported(".~lock.report.xlsx#")
    assert is_supported("Report.DOCX")


def test_markdown_tables_become_rows():
    r = parse_text("| Item | Value |\n|---|---|\n| Capacity (MW) | 5 |\n")
    rows = [row for c in r.chunks for row in c.rows]
    assert rows and rows[0].cells == ["Capacity (MW)", "5"] and rows[0].headers == ["Item", "Value"]


# ----------------------------------------------------------------------------- helper process
def test_helper_process_parses_and_restarts_after_timeout(tmp_path):
    pp = ParserProcess(base_timeout=30)
    try:
        assert pp.ping()
        ok = pp.parse(str(LIB / "Feasibility_Study.docx"))
        assert ok.status == STATUS_OK
        big = tmp_path / "big.txt"
        big.write_text("electrolyzer efficiency: 68.5%\n" * 400_000)
        pp.base_timeout, pp.seconds_per_mb = 0.0001, 0.0
        r = pp.parse(str(big))
        assert r.status == STATUS_TIMEOUT
        pp.base_timeout, pp.seconds_per_mb = 30, 3
        again = pp.parse(str(LIB / "Meeting_Notes_March.txt"))
        assert again.status == STATUS_OK
    finally:
        pp.close()


def test_helper_abort_from_another_thread(tmp_path):
    import threading

    pp = ParserProcess(base_timeout=60)
    try:
        big = tmp_path / "big.txt"
        big.write_text("water consumption: 9 L/kg\n" * 600_000)
        assert pp.ping()
        threading.Timer(0.3, pp.abort).start()
        r = pp.parse(str(big))
        assert r.status in (STATUS_ERROR, STATUS_OK)
        assert pp.parse(str(LIB / "Meeting_Notes_March.txt")).status == STATUS_OK
    finally:
        pp.close()
