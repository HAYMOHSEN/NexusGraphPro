"""Library page: sources (folders/files) and every indexed document with its status."""
from __future__ import annotations

import os
from typing import List, Optional

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMenu,
    QTableView,
    QVBoxLayout,
)

from ...core.models import PROBLEM_STATUSES, STATUS_OK, DocumentInfo
from ...i18n import describe_status, tr
from .. import icons, theme
from ..widgets import Card, EmptyState, Pill, bidi, button, clear_layout, display_path, label, open_path, show_in_folder
from . import Page, refilter


def _size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return str(n)


class DocsModel(QAbstractTableModel):
    COLS = ("library.col.name", "library.col.type", "library.col.status", "library.col.passages", "library.col.facts",
            "library.col.indexed", "library.col.folder")

    def __init__(self):
        super().__init__()
        self.docs: List[DocumentInfo] = []

    def set_docs(self, docs: List[DocumentInfo]) -> None:
        self.beginResetModel()
        self.docs = docs
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self.docs)

    def columnCount(self, parent=QModelIndex()):  # noqa: N802
        return len(self.COLS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: N802
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(self.COLS[section])
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        d = self.docs[index.row()]
        col = index.column()
        pal = theme.current()
        if role == Qt.DisplayRole:
            if col == 0:
                return bidi(d.name)
            if col == 1:
                return d.ext.lstrip(".").upper()
            if col == 2:
                if d.duplicate_of and d.status == STATUS_OK:
                    return tr("library.duplicate_of", name=os.path.basename(d.duplicate_of))
                return describe_status(d.status, d.message)[0]
            if col == 3:
                return d.chunk_count
            if col == 4:
                return d.claim_count
            if col == 5:
                return "\u200e" + d.indexed_at[:16]
            if col == 6:
                return display_path(os.path.dirname(d.path))
        if role == Qt.UserRole:
            return (d.name.lower(), d.ext, d.status, d.chunk_count, d.claim_count, d.indexed_at, d.path.lower())[col]
        if role == Qt.ForegroundRole and col == 2:
            if d.status in PROBLEM_STATUSES:
                return QColor(pal.amber)
            if d.duplicate_of:
                return QColor(pal.text2)
            return QColor(pal.success)
        if role == Qt.DecorationRole and col == 2:
            if d.status in PROBLEM_STATUSES:
                return icons.icon("alert", pal.amber, 16)
            return icons.icon("copy" if d.duplicate_of else "check_circle", pal.text3 if d.duplicate_of else pal.success, 16)
        if role == Qt.ToolTipRole:
            lbl, why = describe_status(d.status, d.message)
            return f"{display_path(d.path)}\n{_size(d.size)} · {lbl}" + (f"\n{why}" if why else "")
        if role == Qt.TextAlignmentRole and col in (3, 4):
            return int(Qt.AlignCenter)
        return None


class _DocsProxy(QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        self.mode = "all"
        self.text = ""
        self.setSortRole(Qt.UserRole)

    def filterAcceptsRow(self, row, parent):  # noqa: N802
        d = self.sourceModel().docs[row]
        if self.mode == "ok" and d.status != STATUS_OK:
            return False
        if self.mode == "problems" and d.status not in PROBLEM_STATUSES:
            return False
        if self.mode == "duplicates" and not d.duplicate_of:
            return False
        if self.text and self.text not in d.name.lower():
            return False
        return True


class LibraryPage(Page):
    def __init__(self, win):
        actions = [
            button(tr("library.add_folder"), "folder_plus", "Primary", tooltip="Ctrl+O", on_click=win.choose_folder),
            button(tr("library.add_files"), "file_plus", tooltip="Ctrl+Shift+O", on_click=win.choose_files),
            button(tr("library.rescan"), "refresh", tooltip="F5", on_click=win.c.rescan_all),
        ]
        super().__init__(win, tr("library.title"), tr("library.subtitle"), actions=actions, scroll=False)
        self.sources_card = Card(tr("library.sources"))
        self.sources_list = QVBoxLayout()
        self.sources_list.setSpacing(6)
        self.sources_card.body.addLayout(self.sources_list)
        self.body.addWidget(self.sources_card)

        docs_card = Card(tr("library.documents"))
        bar = QHBoxLayout()
        bar.setSpacing(10)
        self.mode = QComboBox()
        for key, mode in (("library.filter.all", "all"), ("library.filter.ok", "ok"),
                          ("library.filter.problems", "problems"), ("library.filter.duplicates", "duplicates")):
            self.mode.addItem(tr(key), mode)
        self.mode.setAccessibleName(tr("library.col.status"))
        self.mode.currentIndexChanged.connect(self._apply_filter)
        bar.addWidget(self.mode)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr("library.filter_placeholder"))
        self.filter.setAccessibleName(tr("library.filter_placeholder"))
        self.filter.setClearButtonEnabled(True)
        self.filter.textChanged.connect(self._apply_filter)
        self.filter.setMaximumWidth(320)
        bar.addWidget(self.filter, 1)
        bar.addStretch(1)
        self.counts = label("", "Muted")
        bar.addWidget(self.counts)
        docs_card.body.addLayout(bar)
        self.model = DocsModel()
        self.proxy = _DocsProxy()
        self.proxy.setSourceModel(self.model)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.sortByColumn(0, Qt.AscendingOrder)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(32)
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._menu)
        self.table.doubleClicked.connect(lambda idx: self._open(self._doc_at(idx)))
        self.table.setAccessibleName(tr("library.documents"))
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c in range(1, 6):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        hh.setSectionResizeMode(6, QHeaderView.Interactive)
        hh.resizeSection(6, 240)
        self.table.selectionModel().selectionChanged.connect(self._on_select)
        docs_card.body.addWidget(self.table, 1)
        self.detail = label(tr("library.select_hint"), "Muted", wrap=True, selectable=True)
        docs_card.body.addWidget(self.detail)
        self.body.addWidget(docs_card, 1)
        QShortcut(QKeySequence.Delete, self.table, activated=self._remove_selected)
        self.c.sources_changed.connect(lambda: self.mark_dirty(self.isVisible()))

    # ------------------------------------------------------------------ data
    def populate(self) -> None:
        self._render_sources()
        docs = self.c.db.list_documents()
        self.model.set_docs(docs)
        problems = sum(1 for d in docs if d.status in PROBLEM_STATUSES)
        self.counts.setText(tr("library.counts", docs=f"{len(docs):,}", problems=problems))

    def _render_sources(self) -> None:
        clear_layout(self.sources_list)
        pal = theme.current()
        s = self.c.settings
        if not s.folders and not s.files:
            self.sources_list.addWidget(EmptyState("library", tr("library.empty"), tr("library.empty_body")))
            return
        for path, is_dir in [(f, True) for f in s.folders] + [(f, False) for f in s.files]:
            row = QHBoxLayout()
            row.setSpacing(10)
            ic = QLabel()
            exists = os.path.isdir(path) if is_dir else os.path.isfile(path)
            ic.setPixmap(icons.pixmap("folder" if is_dir else "file", pal.accent if exists else pal.amber, 18))
            row.addWidget(ic)
            name = label(display_path(path))
            name.setToolTip(display_path(path))
            name.setTextInteractionFlags(Qt.TextSelectableByMouse)
            row.addWidget(name, 1)
            if not exists:
                row.addWidget(Pill(tr("library.src.missing"), "medium"))
            elif not is_dir:
                row.addWidget(Pill(tr("library.src.file"), "neutral"))
            elif self.c.is_watching(path):
                row.addWidget(Pill(tr("library.src.watching"), "ok"))
            else:
                row.addWidget(Pill(tr("library.src.not_watching"), "neutral"))
            row.addWidget(button("", "folder", "Subtle", tooltip=tr("library.ctx.show"),
                                 on_click=lambda p=path: self._err(show_in_folder(p))))
            row.addWidget(button(tr("library.remove_source"), "trash", "Subtle", on_click=lambda p=path: self._remove_source(p)))
            self.sources_list.addLayout(row)
        if s.excluded:
            row = QHBoxLayout()
            row.setSpacing(8)
            ic = QLabel()
            ic.setPixmap(icons.pixmap("eye_off", pal.text3, 16))
            row.addWidget(ic)
            row.addWidget(label(tr("library.excluded", n=len(s.excluded)), "Faint"))
            row.addWidget(button(tr("library.restore_excluded"), kind="Link", on_click=self.c.restore_excluded))
            row.addStretch(1)
            self.sources_list.addLayout(row)

    def show_problems(self) -> None:
        self.win.goto(5)
        self.mode.setCurrentIndex(2)

    def _apply_filter(self) -> None:
        refilter(self.proxy, mode=self.mode.currentData(), text=self.filter.text().strip().lower())

    def _doc_at(self, proxy_index) -> Optional[DocumentInfo]:
        if not proxy_index.isValid():
            return None
        return self.model.docs[self.proxy.mapToSource(proxy_index).row()]

    def _selected(self) -> List[DocumentInfo]:
        return [self.model.docs[self.proxy.mapToSource(i).row()] for i in self.table.selectionModel().selectedRows()]

    def _on_select(self, *_a) -> None:
        sel = self._selected()
        if len(sel) != 1:
            self.detail.setText(tr("library.select_hint") if not sel else f"{len(sel)}")
            return
        d = sel[0]
        lbl, why = describe_status(d.status, d.message)
        extra = f" — {why}" if why else ""
        dup = f" · {tr('library.duplicate_of', name=d.duplicate_of)}" if d.duplicate_of else ""
        self.detail.setText(f"{display_path(d.path)} · {_size(d.size)} · {lbl}{extra}{dup}")

    # ------------------------------------------------------------------ actions
    def _err(self, msg) -> None:
        if msg:
            self.win.toast(msg, "error")

    def _open(self, d: Optional[DocumentInfo]) -> None:
        if d is not None:
            self._err(open_path(d.path))

    def _menu(self, pos) -> None:
        sel = self._selected()
        if not sel:
            return
        m = QMenu(self)
        if len(sel) == 1:
            m.addAction(icons.icon("open"), tr("library.ctx.open"), lambda: self._open(sel[0]))
            m.addAction(icons.icon("folder"), tr("library.ctx.show"), lambda: self._err(show_in_folder(sel[0].path)))
            if sel[0].status == STATUS_OK:
                m.addAction(icons.icon("radar"), tr("library.ctx.check"), lambda: self.c.check_draft(sel[0].path))
            m.addSeparator()
        m.addAction(icons.icon("refresh"), tr("library.ctx.reindex"), lambda: self.c.reindex([d.path for d in sel]))
        m.addAction(icons.icon("trash"), tr("library.remove_source"), self._remove_selected)
        m.exec(self.table.viewport().mapToGlobal(pos))

    def _remove_selected(self) -> None:
        sel = self._selected()
        if not sel:
            return
        name = sel[0].name if len(sel) == 1 else f"{len(sel)} × {tr('library.documents')}"
        if self.win.confirm(tr("library.remove_confirm.title"), tr("library.remove_confirm.body", name=name), tr("dialog.remove")):
            self.c.remove_documents([(d.id, d.path) for d in sel])

    def _remove_source(self, path: str) -> None:
        name = os.path.basename(path.rstrip("\\/")) or path
        if self.win.confirm(tr("library.remove_confirm.title"), tr("library.remove_confirm.body", name=name), tr("dialog.remove")):
            self.c.remove_source(path)
