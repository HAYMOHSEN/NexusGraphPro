"""End-to-end UI workflows on the real widgets (offscreen Qt)."""
import os
import time

import pytest



def pump(seconds: float = 0.3):
    from PySide6.QtCore import QCoreApplication

    end = time.time() + seconds
    while time.time() < end:
        QCoreApplication.processEvents()
        time.sleep(0.01)


def wait_idle(c, timeout=60):
    end = time.time() + timeout
    pump(0.3)
    while time.time() < end and (c.indexer.busy or not c.indexer._jobs.empty()):
        pump(0.1)
    pump(0.6)


@pytest.fixture
def controller(qapp, data_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    docs = tmp_path / "Documents"
    docs.mkdir()
    from nexusgraph import paths
    monkeypatch.setattr(paths, "documents_dir", lambda: docs)
    from nexusgraph.settings import SettingsStore
    from nexusgraph.ui.controller import AppController

    store = SettingsStore()
    s, migrated = store.load()
    s.language, s.theme = "en", "light"
    c = AppController(qapp, store, s, migrated)
    c.start()
    monkeypatch.setattr(type(c.window), "confirm", lambda self, *a: True)
    pump(0.3)
    yield c
    c._quitting = False
    c.quit()
    pump(0.2)


def test_onboarding_samples_and_every_page(controller):
    c = controller
    w = c.window
    assert c.db.stats()["documents"] == 0
    draft = c.install_samples()
    assert draft and os.path.exists(draft)
    wait_idle(c)
    assert c.db.stats()["indexed"] == 7
    for i in range(8):
        w.goto(i)
        pump(0.6)
        assert w.current_page() == i
    w.goto(1)
    w.pages[1].run_query("electrolyzer efficiency")
    pump(1.0)
    cards = [w.pages[1].results.itemAt(i).widget() for i in range(w.pages[1].results.count())]
    assert any(type(x).__name__ == "ResultCard" for x in cards)


def test_radar_check_dismiss_and_export(controller, tmp_path, monkeypatch):
    c = controller
    w = c.window
    draft = c.install_samples()
    wait_idle(c)
    got = []
    c.radar_finished.connect(lambda rr: got.append(rr))
    c.check_draft(draft)
    end = time.time() + 30
    while not got and time.time() < end:
        pump(0.1)
    rr = got[0]
    assert rr is not None and len(rr.conflicts) >= 10
    page = w.pages[2]
    first = rr.conflicts[0]
    page.dismiss(first, None)
    assert first.key in c.db.dismissed_keys()
    assert all(a.key != first.key for a in c.last_radar.conflicts)
    from PySide6.QtWidgets import QFileDialog

    for ext in (".html", ".md", ".csv"):
        out = tmp_path / f"report{ext}"
        monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a, out=out: (str(out), ""))
        page._export()
        assert out.exists() and out.stat().st_size > 200
    # pasted text
    got.clear()
    c.check_text("Electrolyzer efficiency: 75%")
    end = time.time() + 30
    while not got and time.time() < end:
        pump(0.1)
    assert got[0].conflicts


def test_sample_reinstall_preserves_edits(controller):
    from pathlib import Path
    c = controller
    draft = Path(c.install_samples())
    wait_idle(c)
    draft.write_bytes(b"user-edited draft")
    assert Path(c.install_samples()) == draft
    wait_idle(c)
    assert draft.read_bytes() == b"user-edited draft"


def test_minimum_window_navigation(controller):
    c = controller
    for lang, theme in (("en", "light"), ("ar", "dark")):
        c.settings.language = lang
        c.settings.theme = theme
        c.recreate_window()
        w = c.window
        w.resize(980, 640)
        pump()
        assert w.rail.width() == 84
        for index, nav in enumerate(w.nav_buttons):
            assert nav.accessibleName() and nav.toolTip()
            nav.click()
            pump(0.05)
            assert w.current_page() == index
        w.resize(1320, 840)
        pump()
        assert all(nav.text() for nav in w.nav_buttons)


def test_language_and_theme_switch_rebuild_window(controller):
    c = controller
    old = c.window
    c.update_setting("language", "ar")
    pump(0.8)
    from PySide6.QtCore import Qt
    from nexusgraph.i18n import language

    assert c.window is not old and language() == "ar"
    assert c.app.layoutDirection() == Qt.RightToLeft
    c.update_setting("theme", "dark")
    pump(0.8)
    from nexusgraph.ui import theme

    assert theme.current().name == "dark"
    c.update_setting("language", "en")
    c.update_setting("theme", "light")
    pump(0.8)
    assert c.app.layoutDirection() == Qt.LeftToRight


def test_library_management(controller, tmp_path):
    c = controller
    folder = tmp_path / "Docs"
    (folder / "sub").mkdir(parents=True)
    (folder / "a.md").write_text("Budget: $5 million")
    (folder / "sub" / "b.txt").write_text("Budget: $6 million")
    assert c.add_folder(str(folder))
    wait_idle(c)
    assert c.db.stats()["indexed"] == 2
    assert not c.add_folder(str(folder / "sub"))  # already covered
    docs = c.db.list_documents()
    b = next(d for d in docs if d.name == "b.txt")
    c.remove_documents([(b.id, b.path)])
    wait_idle(c)
    c.rescan_all()
    wait_idle(c)
    assert {d.name for d in c.db.list_documents()} == {"a.md"}  # excluded file stays out
    c.restore_excluded()
    wait_idle(c)
    assert c.db.stats()["indexed"] == 2
    single = tmp_path / "single.md"
    single.write_text("Capacity: 5 MW")
    assert c.add_files([str(single), str(tmp_path / "nope.exe")]) == 1
    wait_idle(c)
    assert c.db.stats()["indexed"] == 3
    c.remove_source(str(folder))
    wait_idle(c)
    assert {d.name for d in c.db.list_documents()} == {"single.md"}
    page = c.window.pages[5]
    c.window.goto(5)
    pump(0.5)
    assert page.model.rowCount() == 1


def test_live_watch_update_and_alert(controller, tmp_path):
    c = controller
    folder = tmp_path / "Live"
    folder.mkdir()
    (folder / "budget.md").write_text("Maintenance margin: 12.8%")
    c.add_folder(str(folder))
    wait_idle(c)
    toasts = []
    orig = c.window.toast
    c.window.toast = lambda text, *a, **k: (toasts.append(text), orig(text, *a, **k))
    (folder / "notes.md").write_text("Maintenance margin: 15%")
    end = time.time() + 20
    while time.time() < end and c.db.stats()["indexed"] < 2:
        pump(0.2)
    assert c.db.stats()["indexed"] == 2
    end = time.time() + 10
    while time.time() < end and not any("Live radar" in t for t in toasts):
        pump(0.2)
    assert any("Live radar" in t for t in toasts)
    (folder / "notes.md").unlink()
    end = time.time() + 20
    while time.time() < end and c.db.stats()["documents"] > 1:
        pump(0.2)
    assert c.db.stats()["documents"] == 1


def test_cancel_and_rebuild(controller, tmp_path):
    c = controller
    folder = tmp_path / "Many"
    folder.mkdir()
    for i in range(120):
        (folder / f"n{i}.md").write_text(f"Capacity: {i} MW\n" + "grid storage " * 200)
    c.add_folder(str(folder))
    pump(0.6)
    c.cancel_indexing()
    wait_idle(c)
    partial = c.db.stats()["indexed"]
    assert partial < 120
    c.rebuild_index()
    wait_idle(c, 120)
    assert c.db.stats()["indexed"] == 120
    c.clear_library()
    wait_idle(c)
    assert c.db.stats()["documents"] == 0 and not c.settings.folders


def test_settings_persist(controller):
    c = controller
    c.update_setting("tolerance_pct", 2.5)
    c.update_setting("auto_watch", False)
    from nexusgraph.settings import SettingsStore

    s, _ = SettingsStore().load()
    assert s.tolerance_pct == 2.5 and s.auto_watch is False
    c.reset_settings()
    pump(0.5)
    s, _ = SettingsStore().load()
    assert s.tolerance_pct == 1.0 and s.auto_watch is True
