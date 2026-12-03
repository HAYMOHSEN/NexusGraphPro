"""Search page."""
from __future__ import annotations

from PySide6.QtCore import QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QComboBox, QFrame, QHBoxLayout, QLineEdit, QProgressBar, QVBoxLayout

from ...core.models import SearchHit
from ...core.parser import SUPPORTED_EXTENSIONS
from ...core.search import SearchEngine
from ...i18n import format_location, tr
from .. import icons, theme
from ..widgets import Card, EmptyState, Pill, TypeBadge, bidi, button, display_path, citation, clear_layout, label, open_path, show_in_folder
from ..workers import run_in_background
from . import Page, alive


class ResultCard(QFrame):
    def __init__(self, page: "SearchPage", hit: SearchHit):
        super().__init__()
        self.setObjectName("ResultCard")
        self.hit = hit
        pal = theme.current()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(16, 12, 12, 10)
        lay.setSpacing(6)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(TypeBadge(hit.ext))
        name = label(bidi(hit.doc_name), "Strong")
        name.setToolTip(display_path(hit.doc_path))
        top.addWidget(name)
        top.addWidget(Pill(format_location(hit.location), "neutral"))
        if hit.title:
            top.addWidget(label(tr("search.under", title=hit.title[:60]), "Faint"))
        top.addStretch(1)
        meter = QProgressBar()
        meter.setRange(0, 100)
        meter.setValue(int(hit.relevance * 100))
        meter.setFixedWidth(70)
        meter.setTextVisible(False)
        meter.setToolTip(f"{int(hit.relevance * 100)}%")
        meter.setAccessibleName(f"{int(hit.relevance * 100)}%")
        top.addWidget(meter)
        lay.addLayout(top)
        snip = label(hit.snippet_html, wrap=True, rich=True, selectable=True)
        snip.setStyleSheet(f"color: {pal.text}; font-size: 10.5pt;")
        lay.addWidget(snip)
        actions = QHBoxLayout()
        actions.setSpacing(2)
        actions.addWidget(button(tr("search.open"), "open", "Subtle", on_click=lambda: page.open_file(hit.doc_path)))
        actions.addWidget(button(tr("search.show"), "folder", "Subtle", on_click=lambda: page.show_file(hit.doc_path)))
        actions.addWidget(button(tr("search.copy"), "copy", "Subtle", on_click=lambda: page.copy(hit)))
        if hit.duplicates:
            actions.addWidget(label(tr("search.duplicates", n=hit.duplicates), "Faint"))
        actions.addStretch(1)
        lay.addLayout(actions)
        self.setAccessibleName(f"{hit.doc_name}, {format_location(hit.location)}")

    def mouseDoubleClickEvent(self, e):  # noqa: N802
        open_path(self.hit.doc_path)


class SearchPage(Page):
    def __init__(self, win):
        super().__init__(win, tr("search.title"), tr("search.subtitle"))
        self.engine = SearchEngine(self.c.db)
        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.input = QLineEdit()
        self.input.setObjectName("BigSearch")
        self.input.setPlaceholderText(tr("search.placeholder"))
        self.input.setAccessibleName(tr("search.title"))
        self.input.setClearButtonEnabled(True)
        self.input.addAction(icons.icon("search"), QLineEdit.LeadingPosition)
        self.input.returnPressed.connect(self._search_now)
        self.input.textChanged.connect(lambda _t: self._debounce.start())
        bar.addWidget(self.input, 1)
        self.type_box = QComboBox()
        self.type_box.setAccessibleName(tr("search.filter.all"))
        self.type_box.addItem(tr("search.filter.all"), "")
        for ext in SUPPORTED_EXTENSIONS:
            if ext != ".markdown":
                self.type_box.addItem(ext.lstrip(".").upper(), ext)
        self.type_box.currentIndexChanged.connect(lambda _i: self._search_now())
        bar.addWidget(self.type_box)
        bar.addWidget(button(tr("search.button"), "search", "Primary", on_click=self._search_now))
        self.body.addLayout(bar)
        self.info = label("", "Muted")
        self.body.addWidget(self.info)
        self.results = QVBoxLayout()
        self.results.setSpacing(10)
        self.body.addLayout(self.results)
        self.body.addStretch(1)
        self._debounce = QTimer(self)
        self._debounce.setSingleShot(True)
        self._debounce.setInterval(350)
        self._debounce.timeout.connect(self._search_now)
        self._token = 0
        self._last_query = None

    def focus_input(self) -> None:
        self.input.setFocus()
        self.input.selectAll()

    def run_query(self, q: str) -> None:
        self.input.setText(q)
        self._search_now()

    def populate(self) -> None:
        if self.input.text().strip():
            self._last_query = None
            self._search_now()
        else:
            self._show_tips()

    def _show_tips(self) -> None:
        clear_layout(self.results)
        self.info.setText("")
        if self.c.db.stats()["indexed"] == 0:
            self.results.addWidget(EmptyState("library", tr("search.no_library"), tr("search.no_library_hint"),
                                              [button(tr("library.add_folder"), "folder_plus", "Primary", on_click=self.win.choose_folder)]))
            return
        tips = Card(tr("search.tips.title"))
        tips.body.addWidget(label(tr("search.tips.body"), "Muted", wrap=True, rich=True))
        self.results.addWidget(tips)

    def _search_now(self) -> None:
        self._debounce.stop()
        q = self.input.text().strip()
        exts = self.type_box.currentData()
        key = (q, exts)
        if not q:
            self._last_query = None
            self._show_tips()
            return
        if key == self._last_query:
            return
        self._last_query = key
        self._token += 1
        token = self._token
        ext_set = {exts} | ({".markdown"} if exts == ".md" else set()) if exts else None
        engine = self.engine

        def work():
            return engine.search(q, limit=40, extensions=ext_set)

        def done(hits):
            if not alive(self) or token != self._token:
                return
            self._render(q, hits)

        run_in_background(work, done, lambda msg: alive(self) and self.win.toast(tr("error.body"), "error"))

    def _render(self, q: str, hits) -> None:
        clear_layout(self.results)
        if not hits:
            self.info.setText("")
            if self.c.db.stats()["indexed"] == 0:
                self._show_tips()
                return
            self.results.addWidget(EmptyState("search", tr("search.no_results", q=q), tr("search.no_results_hint")))
            return
        self.info.setText(tr("search.results", n=len(hits), q=q))
        for h in hits:
            self.results.addWidget(ResultCard(self, h))
        if self.scroll_area is not None:
            self.scroll_area.verticalScrollBar().setValue(0)

    def open_file(self, path: str) -> None:
        err = open_path(path)
        if err:
            self.win.toast(err, "error")

    def show_file(self, path: str) -> None:
        err = show_in_folder(path)
        if err:
            self.win.toast(err, "error")

    def copy(self, hit: SearchHit) -> None:
        QGuiApplication.clipboard().setText(f"{citation(hit.doc_name, hit.location)}\n“{hit.snippet}”\n{hit.doc_path}")
        self.win.toast(tr("search.copied"), "success", timeout_ms=2500)
