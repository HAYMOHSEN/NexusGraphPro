"""Database, indexing, search, graph, settings, watcher and reports."""
import json
import os
import sqlite3
import time


from nexusgraph.core import report
from nexusgraph.core.database import LibraryDB
from nexusgraph.core.graph import build_graph
from nexusgraph.core.models import STATUS_OK
from nexusgraph.core.search import SearchEngine, make_snippet
from nexusgraph.core.watcher import FolderWatcher
from nexusgraph.i18n import format_location, set_language, tr
from nexusgraph.settings import Settings, SettingsStore


# ----------------------------------------------------------------------------- database
def test_damaged_database_is_moved_aside_and_rebuilt(tmp_path):
    p = tmp_path / "library.db"
    p.write_bytes(b"this is not a sqlite database" * 100)
    db = LibraryDB(p)
    assert db.recovered
    assert db.stats()["documents"] == 0
    assert list(tmp_path.glob("library.damaged-*.db"))
    db.close_all()


def test_v1_schema_is_upgraded(tmp_path):
    p = tmp_path / "library.db"
    con = sqlite3.connect(p)
    con.executescript("CREATE TABLE documents (id INTEGER PRIMARY KEY, name TEXT, path TEXT UNIQUE, file_hash TEXT,"
                      " ext TEXT, indexed_at TEXT); INSERT INTO documents VALUES (1,'a','b','c','.md','x');")
    con.commit()
    con.close()
    db = LibraryDB(p)
    assert db.get_meta("schema_version") == "2"
    assert db.stats()["documents"] == 0
    db.close_all()


def test_store_replace_and_cascade(service, sample_library):
    db = service.db
    f = str(sample_library / "Meeting_Notes_March.txt")
    assert service.index_file(f) == "indexed"
    first = db.stats()
    assert service.index_file(f, force=True) == "indexed"
    assert db.stats() == first  # replaced, not duplicated
    db.remove_path(f)
    s = db.stats()
    assert s["documents"] == 0 and s["passages"] == 0 and s["facts"] == 0
    assert db.conn.execute("SELECT count(*) FROM postings").fetchone()[0] == 0


def test_history_and_dismissals(db):
    for i in range(60):
        db.add_check(f"d{i}", "", 1, 2, 3)
    assert len(db.recent_checks(100)) == 50
    db.dismiss("k1")
    assert db.dismissed_keys() == {"k1"}
    assert db.clear_dismissed() == 1


# ----------------------------------------------------------------------------- indexing
def test_cancelled_enumeration_preserves_index(service, sample_library):
    import threading
    service.scan_folder(str(sample_library))
    before = service.db.all_paths()
    cancel = threading.Event()
    cancel.set()
    assert service.scan_folder(str(sample_library), cancel).cancelled
    assert service.scan_sources([str(sample_library)], [], cancel).cancelled
    assert service.db.all_paths() == before


def test_export_failure_preserves_existing_files(tmp_path, monkeypatch):
    target = tmp_path / "نتائج report.csv"
    target.write_text("original")
    neighbour = tmp_path / (target.name + ".tmp")
    neighbour.write_text("unrelated")
    def denied(*args):
        raise PermissionError("locked")
    monkeypatch.setattr(os, "replace", denied)
    import pytest
    with pytest.raises(PermissionError):
        report.save_text(str(target), "replacement")
    assert target.read_text() == "original"
    assert neighbour.read_text() == "unrelated"
    assert set(tmp_path.iterdir()) == {target, neighbour}


def test_incremental_scan_modify_delete_exclude(service, sample_library):
    db = service.db
    s1 = service.scan_sources([str(sample_library)], [])
    assert s1.indexed == 7 and s1.problems == 0
    s2 = service.scan_sources([str(sample_library)], [])
    assert s2.indexed == 0 and s2.unchanged == 7
    notes = sample_library / "Meeting_Notes_March.txt"
    time.sleep(0.01)
    notes.write_text(notes.read_text() + "\nWater storage: 40 m3\n")
    os.utime(notes, (time.time() + 5, time.time() + 5))
    s3 = service.scan_sources([str(sample_library)], [])
    assert s3.indexed == 1
    (sample_library / "Supplier_Quotes.csv").unlink()
    s4 = service.scan_sources([str(sample_library)], [])
    assert s4.removed == 1 and db.stats()["documents"] == 6
    from nexusgraph.core.database import path_key

    service.excluded = lambda: {path_key(str(notes))}
    service.db.remove_path(str(notes))
    s5 = service.scan_sources([str(sample_library)], [])
    assert s5.indexed == 0 and db.stats()["documents"] == 5


def test_hidden_and_tool_folders_are_skipped(service, tmp_path):
    root = tmp_path / "proj"
    (root / ".git").mkdir(parents=True)
    (root / "node_modules").mkdir()
    (root / "docs").mkdir()
    (root / ".git" / "a.md").write_text("Budget: 5 USD")
    (root / "node_modules" / "b.md").write_text("Budget: 5 USD")
    (root / "docs" / "c.md").write_text("Budget: 5 USD")
    (root / "docs" / "~$draft.docx").write_bytes(b"x")
    s = service.scan_sources([str(root)], [])
    assert s.indexed == 1


def test_problem_files_are_recorded_with_reasons(service, tmp_path):
    (tmp_path / "bad.pdf").write_bytes(b"%PDF-1.4 garbage" + os.urandom(200))
    (tmp_path / "empty.txt").write_bytes(b"")
    (tmp_path / "good.md").write_text("Capacity: 5 MW")
    s = service.scan_sources([str(tmp_path)], [])
    assert s.indexed == 1 and s.problems == 2
    probs = {d.name: d.status for d in service.db.problem_documents()}
    assert probs["empty.txt"] == "empty"
    assert probs["bad.pdf"] in ("invalid", "empty", "error")


def test_duplicates_are_flagged(service, tmp_path):
    (tmp_path / "a.md").write_text("Electrolyzer capacity: 5 MW")
    (tmp_path / "b.md").write_text("Electrolyzer capacity: 5 MW")
    service.scan_sources([str(tmp_path)], [])
    docs = service.db.list_documents()
    assert sum(1 for d in docs if d.duplicate_of) == 1
    hits = SearchEngine(service.db).search("electrolyzer")
    assert len(hits) == 1 and hits[0].duplicates == 1


def test_radar_against_indexed_library(service, sample_library, sample_draft):
    service.scan_sources([str(sample_library)], [])
    rr = service.check_draft_file(str(sample_draft), 1.0)
    concepts = {a.concept.lower() for a in rr.conflicts}
    assert {"electrolyzer efficiency", "total project budget", "hydrogen output", "commissioning year",
            "expected payback", "maintenance margin"} <= concepts
    assert {a.concept.lower() for a in rr.confirmed} >= {"solar pv capacity", "electrolyzer capacity"}
    assert [c.concept for c in rr.new_values] == ["Storage tank volume"]
    assert service.db.recent_checks(1)[0][0] == "Draft_Investor_Update.docx"
    rr2 = service.check_draft_text("Electrolyzer efficiency: 68.5%\nSolar PV capacity = 12000 kW", 1.0, "Pasted")
    assert not rr2.conflicts and len(rr2.confirmed) == 2


def test_radar_reports_unreadable_draft(service, tmp_path):
    p = tmp_path / "x.docx"
    p.write_bytes(b"not a docx")
    rr = service.check_draft_file(str(p), 1.0)
    assert rr.parse_status != STATUS_OK and rr.draft_claims == 0


def test_live_check_of_changed_library_file(service, sample_library):
    service.scan_sources([str(sample_library)], [])
    notes = str(sample_library / "Meeting_Notes_March.txt")
    rr = service.check_indexed_document(notes, 1.0)
    assert any(a.concept.lower() == "maintenance margin" for a in rr.conflicts)


def test_indexing_speed_reasonable(service, tmp_path):
    words = "grid storage hydrogen electrolyzer efficiency budget capacity inverter solar wind battery cost".split()
    import random

    rnd = random.Random(1)
    for i in range(150):
        lines = [" ".join(rnd.choice(words) for _ in range(12)) for _ in range(200)]
        lines.append(f"Capacity: {i} MW")
        (tmp_path / f"f{i}.txt").write_text("\n".join(lines))
    t = time.time()
    s = service.scan_sources([str(tmp_path)], [])
    took = time.time() - t
    assert s.indexed == 150
    t = time.time()
    hits = SearchEngine(service.db).search("hydrogen efficiency")
    search_s = time.time() - t
    assert hits
    assert took < 60 and search_s < 2.0, (took, search_s)


# ----------------------------------------------------------------------------- search
def test_search_ranking_variants_prefix_phrase_filter(service, sample_library):
    service.scan_sources([str(sample_library)], [])
    eng = SearchEngine(service.db)
    hits = eng.search("electrolyzer efficiency")
    assert hits[0].doc_name in ("Approved_Budget_2026.xlsx", "Feasibility_Study.docx")
    assert hits[0].relevance == 1.0
    assert eng.search("الكفاءة")[0].doc_name == "ملخص_المشروع.md"
    assert eng.search("كفاءه المحلل")[0].doc_name == "ملخص_المشروع.md"
    assert any(h.doc_name == "Feasibility_Study.docx" for h in eng.search("hydro"))
    phrase = eng.search('"grid connection"')
    assert phrase and all("grid connection" in h.snippet.lower() for h in phrase)
    only_pdf = eng.search("capacity", extensions={".pdf"})
    assert only_pdf and all(h.ext == ".pdf" for h in only_pdf)
    assert eng.search("the and of") == []
    assert eng.search("zzzqqq") == []


def test_snippet_is_html_escaped():
    plain, rich = make_snippet("<script>alert(1)</script> hydrogen budget", {"hydrogen"})
    assert "<script>" not in rich and "&lt;script&gt;" in rich and "<b>hydrogen</b>" in rich


# ----------------------------------------------------------------------------- graph
def test_graph_is_built_and_isolated_documents_stay_close(service, sample_library):
    service.scan_sources([str(sample_library)], [])
    nodes, edges = build_graph(service.db, 40)
    docs = [n for n in nodes if n.node_type == "document"]
    assert len(docs) == 7 and edges
    xs = [abs(n.x) + abs(n.y) for n in nodes]
    assert max(xs) < 2000
    again, _ = build_graph(service.db, 40)
    assert [(n.x, n.y) for n in again] == [(n.x, n.y) for n in nodes]  # deterministic


# ----------------------------------------------------------------------------- settings
def test_settings_validation_and_atomic_save(tmp_path):
    store = SettingsStore(tmp_path / "settings.json")
    s = Settings.from_dict({"tolerance_pct": "999", "theme": "neon", "folders": ["/a", "/a", 5], "max_file_mb": -3,
                            "unknown": 1})
    assert s.tolerance_pct == 50 and s.theme == "system" and len(s.folders) == 1 and s.max_file_mb == 1
    assert store.save(s)
    s.language = "ar"
    assert store.save(s)
    loaded, migrated = store.load()
    assert loaded.language == "ar" and not migrated
    (tmp_path / "settings.json").write_text("{broken json")
    restored, _ = store.load()
    assert restored.folders == s.folders  # came from the backup copy


def test_settings_import_from_version_1(tmp_path):
    (tmp_path / "config.json").write_text(json.dumps({"watched_folders": [str(tmp_path)],
                                                      "contradiction_tolerance_pct": 2.5, "enable_auto_watch": False}))
    s, migrated = SettingsStore(tmp_path / "settings.json").load()
    assert migrated and s.folders == [str(tmp_path)] and s.tolerance_pct == 2.5 and not s.auto_watch


# ----------------------------------------------------------------------------- watcher
def test_watcher_debounce_logic():
    w = FolderWatcher(settle_seconds=2.0)
    w._push("/a/x.docx", "changed")
    w._push("/a/x.docx", "changed")
    w._push("/a/y.md", "removed")
    assert w.take_settled(now=time.monotonic()) == ([], [], [], [])
    changed, removed, _, _ = w.take_settled(now=time.monotonic() + 3)
    assert changed == ["/a/x.docx"] and removed == ["/a/y.md"]
    assert not w.has_pending()


def test_watcher_sees_real_file_events(tmp_path):
    w = FolderWatcher(settle_seconds=0.3)
    w.start([str(tmp_path)])
    try:
        assert w.watched_folders == [str(tmp_path)]
        time.sleep(0.3)
        (tmp_path / "new.md").write_text("Capacity: 5 MW")
        (tmp_path / "ignored.exe").write_bytes(b"x")
        deadline = time.time() + 6
        changed = []
        while time.time() < deadline and not changed:
            time.sleep(0.3)
            changed, _r, _dr, _da = w.take_settled()
        assert [os.path.basename(p) for p in changed] == ["new.md"]
    finally:
        w.stop()


def test_watcher_missing_folder_is_skipped(tmp_path):
    w = FolderWatcher()
    w.start([str(tmp_path / "gone")])
    assert w.watched_folders == []
    w.stop()


# ----------------------------------------------------------------------------- reports & i18n
def test_reports(service, sample_library, sample_draft):
    service.scan_sources([str(sample_library)], [])
    rr = service.check_draft_file(str(sample_draft), 1.0)
    rr.conflicts[0].draft_snippet = "<b>injected</b>"
    for lang in ("en", "ar"):
        set_language(lang)
        html = report.radar_html(rr, tr, format_location, "NexusGraph Pro", lang == "ar")
        assert "&lt;b&gt;injected" in html and ("dir='rtl'" in html) == (lang == "ar")
        md = report.radar_markdown(rr, tr, format_location, "NexusGraph Pro")
        assert md.count("\n") > 10
        csv_text = report.radar_csv(rr, tr, format_location)
        assert csv_text.startswith("﻿") and len(csv_text.splitlines()) == 1 + len(rr.conflicts) + len(rr.confirmed) + len(rr.new_values)
    set_language("en")


def test_location_formatting():
    set_language("en")
    assert format_location("sheet|Budget|row|5") == "Sheet “Budget”, row 5"
    assert format_location("sheet|Budget|rows|1|40") == "Sheet “Budget”, rows 1–40"
    assert format_location("paras|2|6") == "Paragraphs 2–6"
    assert format_location("notes|3") == "Slide 3 notes"
    set_language("ar")
    assert format_location("page|4") == "صفحة 4"
    set_language("en")


def test_every_string_has_both_languages():
    from nexusgraph.i18n import S

    for key, (en, ar) in S.items():
        assert en.strip() and ar.strip(), key
        assert en.count("{") == ar.count("{"), key


def test_arabic_sample_library_end_to_end(service, tmp_path):
    import shutil  # noqa: F811
    from conftest import SAMPLES

    lib = tmp_path / "المكتبة"
    shutil.copytree(SAMPLES / "library_ar", lib)
    s = service.scan_sources([str(lib)], [])
    assert s.indexed == 7 and s.problems == 0
    pdf = next(d for d in service.db.list_documents() if d.ext == ".pdf")
    assert pdf.claim_count >= 3  # Arabic PDF read in logical order
    rr = service.check_draft_file(str(SAMPLES / "drafts_ar" / "مسودة_تحديث_المستثمرين.docx"), 1.0)
    concepts = {a.concept for a in rr.conflicts}
    assert {"كفاءة المحلل الكهربائي", "الميزانية الإجمالية للمشروع", "إنتاج الهيدروجين", "سنة التشغيل"} <= concepts
    assert {a.concept for a in rr.confirmed} >= {"القدرة الشمسية", "قدرة المحلل الكهربائي"}
    hits = SearchEngine(service.db).search("كفاءه المحلل")
    assert hits and hits[0].doc_name in ("الميزانية_المعتمدة_2026.xlsx", "دراسة_الجدوى.docx")
