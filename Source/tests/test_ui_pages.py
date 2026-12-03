"""Page-level UI behaviour: empty states, graph interaction and export, settings, window close."""
import os
import time

import pytest

from test_ui_workflows import controller, pump, wait_idle  # noqa: F401  (fixture re-use)


def test_empty_states_before_any_source(controller):
    w = controller.window
    w.goto(1)
    w.pages[1].run_query("anything")
    pump(0.8)
    from nexusgraph.ui.widgets import EmptyState

    widgets = [w.pages[1].results.itemAt(i).widget() for i in range(w.pages[1].results.count())]
    assert any(isinstance(x, EmptyState) for x in widgets)
    w.goto(4)
    pump(0.8)
    assert w.pages[4].stack.currentIndex() == 1  # map empty state
    w.goto(3)
    pump(0.8)
    assert w.pages[3].stack_empty.isVisible() or not w.pages[3].model.groups


def test_graph_select_highlight_and_export(controller, tmp_path, monkeypatch):
    c = controller
    c.install_samples()
    wait_idle(c)
    w = c.window
    w.goto(4)
    pump(1.5)
    page = w.pages[4]
    view = page.view
    assert view.nodes
    doc_id = next(k for k in view.nodes if k.startswith("doc:"))
    view.select_node(doc_id)
    pump(0.3)
    assert page.details_layout.count() > 1
    concept_id = next(k for k in view.nodes if k.startswith("concept:"))
    view.select_node(concept_id)
    pump(0.3)
    assert view.highlight("electrolyzer") >= 1
    view.highlight("")
    view.zoom(1.2)
    view.fit()
    from PySide6.QtWidgets import QFileDialog

    out = tmp_path / "map.png"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(out), ""))
    page._export()
    assert out.exists() and out.stat().st_size > 10_000


def test_metrics_filter_and_export(controller, tmp_path, monkeypatch):
    c = controller
    c.install_samples()
    wait_idle(c)
    w = c.window
    w.goto(3)
    pump(1.5)
    page = w.pages[3]
    total = page.proxy.rowCount()
    assert total >= 5
    page.only.setChecked(True)
    pump(0.2)
    assert 0 < page.proxy.rowCount() < total
    page.filter.setText("margin")
    pump(0.2)
    assert page.proxy.rowCount() == 1
    from PySide6.QtWidgets import QFileDialog

    out = tmp_path / "metrics.csv"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *a: (str(out), ""))
    page._export()
    assert out.read_text(encoding="utf-8-sig").count("\n") > 5


def test_settings_page_and_restore_dismissed(controller):
    c = controller
    w = c.window
    c.db.dismiss("abc")
    w.goto(6)
    pump(0.5)
    page = w.pages[6]
    assert page.restore_btn.isEnabled()
    page._restore()
    assert not c.db.dismissed_keys()
    page.tol.setValue(3.0)
    page.tol.editingFinished.emit()
    assert c.settings.tolerance_pct == 3.0


def test_window_close_without_tray_quits(controller):
    c = controller
    quit_called = []
    original = c.quit
    c.quit = lambda: quit_called.append(True)  # type: ignore[assignment]
    c.tray = None
    from PySide6.QtGui import QCloseEvent

    ev = QCloseEvent()
    c.on_window_close(ev)
    c.quit = original  # type: ignore[assignment]
    assert quit_called and not ev.isAccepted()


def test_display_helpers(monkeypatch):
    from nexusgraph import i18n
    from nexusgraph.ui.widgets import bidi, display_path

    monkeypatch.setenv("NEXUSGRAPH_DISPLAY_PATH_MAP", "/tmp/x|C:\\Users\\User")
    assert display_path("/tmp/x/Docs/a.md") == "C:\\Users\\User\\Docs\\a.md"
    assert display_path("/other/a.md") == "/other/a.md"
    i18n.set_language("ar")
    assert bidi("ملف.md").startswith("\u200f")
    i18n.set_language("en")
    assert bidi("a.md").startswith("\u200e")
