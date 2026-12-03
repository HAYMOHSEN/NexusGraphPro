"""Contradiction Radar page."""
from __future__ import annotations

import os
from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QProgressBar,
    QTabBar,
    QVBoxLayout,
)

from ... import APP_NAME, i18n, paths
from ...core import report
from ...core.models import ContradictionAlert, QuantitativeClaim, RadarResult
from ...i18n import describe_status, format_location, tr
from .. import icons, theme
from ..widgets import EmptyState, Pill, bidi, button, clear_layout, label, open_path, severity_pill
from . import Page


def fmt_val(text: str, value: float, unit: str) -> str:
    return report._val(text, value, unit)


def diff_text(a: ContradictionAlert) -> str:
    if a.dim == "year":
        return tr("radar.diff_years", n=int(round(abs(a.draft_value - a.existing_value))))
    return tr("radar.diff", d=f"{a.diff_percent:g}")


class PasteDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(tr("radar.paste.title"))
        self.resize(640, 420)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(18, 18, 18, 14)
        self.edit = QPlainTextEdit()
        self.edit.setPlaceholderText(tr("radar.paste.hint"))
        self.edit.setAccessibleName(tr("radar.paste.title"))
        lay.addWidget(self.edit, 1)
        box = QDialogButtonBox()
        ok = box.addButton(tr("radar.paste.check"), QDialogButtonBox.AcceptRole)
        ok.setObjectName("Primary")
        box.addButton(tr("dialog.cancel"), QDialogButtonBox.RejectRole)
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        lay.addWidget(box)
        clip = QGuiApplication.clipboard().text()
        if clip and len(clip) < 200_000:
            self.edit.setPlainText(clip)
            self.edit.selectAll()


class ValueBox(QFrame):
    def __init__(self, caption: str, value: str, snippet: str, tone_color: str = ""):
        super().__init__()
        self.setObjectName("ValueBox")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 9, 12, 10)
        lay.setSpacing(3)
        cap = label(caption, "Faint", wrap=True)
        lay.addWidget(cap)
        v = label(value, "ValueBig", wrap=True, selectable=True)
        if tone_color:
            v.setStyleSheet(f"color: {tone_color};")
        lay.addWidget(v)
        if snippet:
            s = label(snippet, "Muted", wrap=True, selectable=True)
            lay.addWidget(s)


class AlertCard(QFrame):
    def __init__(self, page: "RadarPage", a: ContradictionAlert, confirmed: bool = False):
        super().__init__()
        self.setObjectName("AlertCard")
        pal = theme.current()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 14, 10)
        lay.setSpacing(9)
        top = QHBoxLayout()
        top.setSpacing(10)
        top.addWidget(severity_pill(a.severity))
        top.addWidget(label(a.concept, "SectionTitle"), 1)
        if not confirmed:
            top.addWidget(label(diff_text(a), "Strong"))
        lay.addLayout(top)
        row = QHBoxLayout()
        row.setSpacing(10)
        draft_cap = f"{tr('radar.draft')} · {format_location(a.draft_location)}"
        lib_cap = bidi(f"{tr('radar.library')} · {a.existing_doc} · {format_location(a.existing_location)}")
        draft_color = "" if confirmed else (pal.danger if a.severity == "HIGH" else pal.amber)
        row.addWidget(ValueBox(draft_cap, fmt_val(a.draft_value_text, a.draft_value, a.draft_unit), a.draft_snippet, draft_color), 1)
        row.addWidget(ValueBox(lib_cap, fmt_val(a.existing_value_text, a.existing_value, a.existing_unit), a.existing_snippet), 1)
        lay.addLayout(row)
        actions = QHBoxLayout()
        actions.setSpacing(2)
        actions.addWidget(button(tr("radar.open_ref"), "open", "Subtle", on_click=lambda: page.open_ref(a.existing_path)))
        actions.addWidget(button(tr("radar.copy"), "copy", "Subtle", on_click=lambda: page.copy_alert(a)))
        if not confirmed:
            actions.addWidget(button(tr("radar.dismiss"), "eye_off", "Subtle", on_click=lambda: page.dismiss(a, self)))
        actions.addStretch(1)
        lay.addLayout(actions)
        self.setAccessibleName(f"{tr('severity.' + a.severity)}: {a.concept}")


class NewValueCard(QFrame):
    def __init__(self, c: QuantitativeClaim):
        super().__init__()
        self.setObjectName("AlertCard")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 10, 16, 10)
        lay.setSpacing(12)
        lay.addWidget(Pill(tr("radar.tab.new"), "accent"))
        col = QVBoxLayout()
        col.setSpacing(1)
        col.addWidget(label(c.concept, "Strong"))
        col.addWidget(label(f"{format_location(c.location)} — {c.snippet}", "Muted", wrap=True))
        lay.addLayout(col, 1)
        lay.addWidget(label(fmt_val(c.value_text, c.value, c.unit), "ValueBig"))


class RadarPage(Page):
    def __init__(self, win):
        self.export_btn = None
        super().__init__(win, tr("radar.title"), tr("radar.subtitle"))
        pal = theme.current()
        self.sample_draft: Optional[str] = None

        # drop zone
        self.drop = QFrame()
        self.drop.setObjectName("DropZone")
        dl = QHBoxLayout(self.drop)
        dl.setContentsMargins(22, 18, 22, 18)
        dl.setSpacing(18)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("radar", pal.accent, 40))
        dl.addWidget(ic)
        col = QVBoxLayout()
        col.setSpacing(2)
        col.addWidget(label(tr("radar.drop"), "SectionTitle"))
        col.addWidget(label(tr("radar.drop_hint"), "Muted", wrap=True))
        tol_row = QHBoxLayout()
        tol_row.setSpacing(6)
        self.tol_label = label("", "Faint")
        tol_row.addWidget(self.tol_label)
        tol_row.addWidget(button(tr("radar.change"), kind="Link", on_click=lambda: self.win.goto(6)))
        tol_row.addStretch(1)
        col.addLayout(tol_row)
        dl.addLayout(col, 1)
        btns = QVBoxLayout()
        btns.setSpacing(6)
        btns.addWidget(button(tr("radar.choose"), "file", "Primary", on_click=self.win.choose_draft))
        btns.addWidget(button(tr("radar.paste"), "paste", on_click=self._paste))
        self.sample_btn = button(tr("radar.sample"), "sparkle", "Subtle", on_click=self._check_sample)
        btns.addWidget(self.sample_btn)
        dl.addLayout(btns)
        self.body.addWidget(self.drop)

        # running indicator
        self.running = QFrame()
        rl = QHBoxLayout(self.running)
        rl.setContentsMargins(4, 0, 4, 0)
        self.running_label = label("", "Muted")
        rl.addWidget(self.running_label)
        bar = QProgressBar()
        bar.setRange(0, 0)
        bar.setFixedWidth(200)
        rl.addWidget(bar)
        rl.addStretch(1)
        self.running.hide()
        self.body.addWidget(self.running)

        # results header
        head = QHBoxLayout()
        head.setSpacing(10)
        hcol = QVBoxLayout()
        hcol.setSpacing(2)
        self.result_title = label("", "SectionTitle", wrap=True)
        self.result_summary = label("", "Muted")
        hcol.addWidget(self.result_title)
        hcol.addWidget(self.result_summary)
        head.addLayout(hcol, 1)
        self.export_btn = button(tr("radar.export"), "export", on_click=self._export)
        head.addWidget(self.export_btn, 0, Qt.AlignBottom)
        self.head_widget = QFrame()
        self.head_widget.setLayout(head)
        self.body.addWidget(self.head_widget)
        self.tabs = QTabBar()
        self.tabs.setExpanding(False)
        self.tabs.setDrawBase(False)
        for key in ("radar.tab.conflicts", "radar.tab.confirmed", "radar.tab.new"):
            self.tabs.addTab(tr(key))
        self.tabs.currentChanged.connect(lambda _i: self._render_list())
        self.body.addWidget(self.tabs)
        self.list_layout = QVBoxLayout()
        self.list_layout.setSpacing(10)
        self.body.addLayout(self.list_layout)
        self.body.addStretch(1)
        self.body.addWidget(label(tr("radar.how"), "Faint", wrap=True))

        self.c.radar_started.connect(self._on_started)
        self.c.radar_finished.connect(self._on_finished)
        self._show_result(self.c.last_radar)

    # ------------------------------------------------------------------ state
    def populate(self) -> None:
        self.tol_label.setText(tr("radar.tolerance", tol=f"{self.c.settings.tolerance_pct:g}"))
        if self.sample_draft is None:
            self.sample_draft = self.c.sample_draft_path()
        self.sample_btn.setVisible(bool(self.sample_draft and os.path.exists(self.sample_draft)))

    def set_sample_draft(self, path: str) -> None:
        self.sample_draft = path
        self.populate()

    def set_drop_active(self, active: bool) -> None:
        self.drop.setProperty("active", "true" if active else "false")
        self.drop.style().unpolish(self.drop)
        self.drop.style().polish(self.drop)

    def _paste(self) -> None:
        dlg = PasteDialog(self)
        if dlg.exec() == QDialog.Accepted:
            text = dlg.edit.toPlainText().strip()
            if text:
                self.c.check_text(text)

    def _check_sample(self) -> None:
        if self.sample_draft and os.path.exists(self.sample_draft):
            self.c.check_draft(self.sample_draft)

    def _on_started(self, name: str) -> None:
        self.running_label.setText(tr("radar.checking", name=name))
        self.running.show()

    def _on_finished(self, rr: Optional[RadarResult]) -> None:
        self.running.hide()
        if rr is not None:
            self._show_result(rr)
            if rr.conflicts:
                self.tabs.setCurrentIndex(0)

    # ------------------------------------------------------------------ rendering
    def _show_result(self, rr: Optional[RadarResult]) -> None:
        self.rr = rr
        has = rr is not None
        self.head_widget.setVisible(has)
        self.tabs.setVisible(has and rr.parse_status == "ok" and rr.draft_claims > 0)
        if self.export_btn is not None:
            self.export_btn.setVisible(has and rr.parse_status == "ok" and rr.draft_claims > 0)
        if not has:
            clear_layout(self.list_layout)
            return
        self.result_title.setText(bidi(tr("radar.result_for", name=rr.draft_name)))
        summary = tr("radar.summary", conflicts=len(rr.conflicts), confirmed=len(rr.confirmed), new=len(rr.new_values))
        if rr.dismissed_count:
            summary += " · " + tr("radar.dismissed_count", n=rr.dismissed_count)
        self.result_summary.setText(summary)
        self.tabs.setTabText(0, f"{tr('radar.tab.conflicts')} ({len(rr.conflicts)})")
        self.tabs.setTabText(1, f"{tr('radar.tab.confirmed')} ({len(rr.confirmed)})")
        self.tabs.setTabText(2, f"{tr('radar.tab.new')} ({len(rr.new_values)})")
        self._render_list()

    def _render_list(self) -> None:
        clear_layout(self.list_layout)
        rr = self.rr
        if rr is None:
            return
        if rr.parse_status != "ok":
            lbl, why = describe_status(rr.parse_status, rr.parse_message)
            self.list_layout.addWidget(EmptyState("alert_circle", tr("radar.parse_failed"), f"{lbl}. {why}".strip()))
            self.result_summary.setText("")
            return
        if rr.draft_claims == 0:
            self.list_layout.addWidget(EmptyState("radar", tr("radar.no_claims"), tr("radar.no_claims_body")))
            return
        if rr.library_claims == 0:
            self.list_layout.addWidget(EmptyState("library", tr("radar.empty_library"), "",
                                                  [button(tr("library.add_folder"), "folder_plus", "Primary",
                                                          on_click=self.win.choose_folder)]))
            return
        idx = self.tabs.currentIndex()
        if idx == 0:
            if not rr.conflicts:
                self.list_layout.addWidget(EmptyState("check_circle", tr("radar.no_conflicts"), tr("radar.no_conflicts_body")))
            for a in rr.conflicts[:300]:
                self.list_layout.addWidget(AlertCard(self, a))
        elif idx == 1:
            if not rr.confirmed:
                self.list_layout.addWidget(label(tr("radar.empty_conf"), "Muted"))
            for a in rr.confirmed[:300]:
                self.list_layout.addWidget(AlertCard(self, a, confirmed=True))
        else:
            if not rr.new_values:
                self.list_layout.addWidget(label(tr("radar.empty_new"), "Muted"))
            for c in rr.new_values[:300]:
                self.list_layout.addWidget(NewValueCard(c))

    # ------------------------------------------------------------------ actions
    def open_ref(self, path: str) -> None:
        err = open_path(path)
        if err:
            self.win.toast(err, "error")

    def copy_alert(self, a: ContradictionAlert) -> None:
        text = (
            f"{a.concept}\n"
            f"{tr('radar.draft')}: {fmt_val(a.draft_value_text, a.draft_value, a.draft_unit)} ({format_location(a.draft_location)})\n"
            f"{tr('radar.library')}: {fmt_val(a.existing_value_text, a.existing_value, a.existing_unit)} — "
            f"{a.existing_doc}, {format_location(a.existing_location)}\n"
            f"{diff_text(a)}"
        )
        QGuiApplication.clipboard().setText(text)
        self.win.toast(tr("radar.copied"), "success", timeout_ms=2500)

    def dismiss(self, a: ContradictionAlert, card: QFrame) -> None:
        self.c.dismiss_alert(a.key)
        self._show_result(self.c.last_radar)
        self.win.toast(tr("radar.dismissed"), "success", timeout_ms=3500)

    def _export(self) -> None:
        rr = self.rr
        if rr is None:
            return
        base = os.path.splitext(rr.draft_name)[0] or "draft"
        safe = "".join(ch for ch in base if ch not in '<>:"/\\|?*')[:80]
        default = str(paths.documents_dir() / f"Radar - {safe}.html")
        filters = "HTML (*.html);;Markdown (*.md);;CSV (*.csv)"
        path, chosen = QFileDialog.getSaveFileName(self, tr("radar.export"), default, filters)
        if not path:
            return
        ext = os.path.splitext(path)[1].lower()
        if ext not in (".html", ".md", ".csv"):
            ext = ".md" if "Markdown" in chosen else ".csv" if "CSV" in chosen else ".html"
            path += ext
        try:
            if ext == ".md":
                content = report.radar_markdown(rr, tr, format_location, APP_NAME)
            elif ext == ".csv":
                content = report.radar_csv(rr, tr, format_location)
            else:
                content = report.radar_html(rr, tr, format_location, APP_NAME, i18n.is_rtl())
            report.save_text(path, content)
        except OSError as exc:
            self.win.toast(tr("toast.export_failed", err=exc.strerror or str(exc)), "error")
            return
        self.win.toast(tr("radar.export.saved", path=os.path.basename(path)), "success", tr("search.open"),
                       lambda: open_path(path))
