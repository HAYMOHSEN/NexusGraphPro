"""Metrics page: every repeated figure in the library, its spread and its history."""
from __future__ import annotations

import os
from datetime import datetime
from typing import List

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QScrollArea,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from ... import paths
from ...core import radar, report
from ...core.models import MetricGroup
from ...i18n import format_location, tr
from .. import icons, theme
from ..widgets import Card, EmptyState, Pill, ToggleSwitch, TypeBadge, bidi, button, clear_layout, label, open_path
from ..workers import run_in_background
from . import Page, refilter, alive


def _range_text(g: MetricGroup) -> str:
    vals = [(o.base_value, o) for o in g.occurrences]
    lo = min(vals, key=lambda t: t[0])[1]
    hi = max(vals, key=lambda t: t[0])[1]
    lo_t = report._val(lo.value_text, lo.value, lo.unit)
    hi_t = report._val(hi.value_text, hi.value, hi.unit)
    return lo_t if lo.base_value == hi.base_value else f"{lo_t} – {hi_t}"


class MetricsModel(QAbstractTableModel):
    COLS = ("metrics.col.metric", "metrics.col.docs", "metrics.col.values", "metrics.col.spread", "metrics.col.status")

    def __init__(self):
        super().__init__()
        self.groups: List[MetricGroup] = []

    def set_groups(self, groups: List[MetricGroup]) -> None:
        self.beginResetModel()
        self.groups = groups
        self.endResetModel()

    def rowCount(self, parent=QModelIndex()):  # noqa: N802
        return 0 if parent.isValid() else len(self.groups)

    def columnCount(self, parent=QModelIndex()):  # noqa: N802
        return len(self.COLS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):  # noqa: N802
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return tr(self.COLS[section])
        return None

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        g = self.groups[index.row()]
        col = index.column()
        pal = theme.current()
        if role == Qt.DisplayRole:
            if col == 0:
                return g.label
            if col == 1:
                return g.doc_count
            if col == 2:
                return _range_text(g)
            if col == 3:
                return "—" if g.consistent else f"{g.spread_percent:g}%"
            if col == 4:
                return tr("metrics.consistent") if g.consistent else tr("metrics.varies")
        if role == Qt.UserRole:  # sort keys
            return (g.label.lower(), g.doc_count, _range_text(g), g.spread_percent, 0 if g.consistent else 1)[col]
        if role == Qt.ForegroundRole and col == 4:
            return QColor(pal.success if g.consistent else pal.amber)
        if role == Qt.DecorationRole and col == 4:
            return icons.icon("check_circle" if g.consistent else "alert", pal.success if g.consistent else pal.amber, 16)
        if role == Qt.ToolTipRole and col == 0:
            return g.label
        if role == Qt.TextAlignmentRole and col in (1, 3):
            return int(Qt.AlignCenter)
        return None


class _Proxy(QSortFilterProxyModel):
    def __init__(self):
        super().__init__()
        self.only_varies = False
        self.text = ""
        self.setSortRole(Qt.UserRole)

    def filterAcceptsRow(self, row, parent):  # noqa: N802
        g = self.sourceModel().groups[row]
        if self.only_varies and g.consistent:
            return False
        if self.text and self.text not in g.label.lower():
            return False
        return True


class MetricsPage(Page):
    def __init__(self, win):
        self.export = button(tr("metrics.export"), "export")
        super().__init__(win, tr("metrics.title"), tr("metrics.subtitle"), actions=[self.export], scroll=False)
        self.export.clicked.connect(self._export)
        bar = QHBoxLayout()
        bar.setSpacing(12)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr("metrics.filter"))
        self.filter.setAccessibleName(tr("metrics.filter"))
        self.filter.setClearButtonEnabled(True)
        self.filter.addAction(icons.icon("filter"), QLineEdit.LeadingPosition)
        self.filter.textChanged.connect(self._apply_filter)
        self.filter.setMaximumWidth(380)
        bar.addWidget(self.filter, 1)
        self.only = ToggleSwitch(tr("metrics.only_varies"))
        self.only.toggled.connect(self._apply_filter)
        bar.addWidget(self.only)
        bar.addStretch(1)
        self.summary = label("", "Muted")
        bar.addWidget(self.summary)
        self.body.addLayout(bar)

        self.model = MetricsModel()
        self.proxy = _Proxy()
        self.proxy.setSourceModel(self.model)
        self.table = QTableView()
        self.table.setModel(self.proxy)
        self.table.setSortingEnabled(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setAlternatingRowColors(True)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setWordWrap(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Stretch)
        for c in (1, 2, 3, 4):
            hh.setSectionResizeMode(c, QHeaderView.ResizeToContents)
        self.table.setAccessibleName(tr("metrics.title"))
        self.table.selectionModel().selectionChanged.connect(self._on_select)

        self.detail = Card(tr("metrics.detail.title"))
        self.detail.setMinimumWidth(340)
        self.detail_hint = label(tr("metrics.detail.pick"), "Muted", wrap=True)
        self.detail.body.addWidget(self.detail_hint)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        inner = QWidget()
        self.detail_list = QVBoxLayout(inner)
        self.detail_list.setContentsMargins(0, 0, 4, 0)
        self.detail_list.setSpacing(8)
        scroll.setWidget(inner)
        self.detail.body.addWidget(scroll, 1)

        self.split = QSplitter(Qt.Horizontal)
        self.split.addWidget(self.table)
        self.split.addWidget(self.detail)
        self.split.setStretchFactor(0, 3)
        self.split.setStretchFactor(1, 2)
        self.split.setChildrenCollapsible(False)
        self.stack_empty = EmptyState("metrics", tr("metrics.empty"), tr("metrics.empty_body"))
        self.stack_empty.hide()
        self.body.addWidget(self.split, 1)
        self.body.addWidget(self.stack_empty, 1)
        self._token = 0

    def populate(self) -> None:
        self._token += 1
        token = self._token
        tol = self.c.settings.tolerance_pct
        db = self.c.db

        def work():
            return radar.audit_library(db.all_claims(), tol, db.doc_ids_by_path())

        def done(groups):
            if alive(self) and token == self._token:
                self._set_groups(groups)

        run_in_background(work, done)

    def _set_groups(self, groups: List[MetricGroup]) -> None:
        self.model.set_groups(groups)
        varies = sum(1 for g in groups if not g.consistent)
        self.summary.setText(tr("metrics.summary", n=len(groups), v=varies))
        empty = not groups
        self.split.setVisible(not empty)
        self.stack_empty.setVisible(empty)
        self.export.setEnabled(not empty)
        self._clear_detail()
        if groups:
            self.table.sortByColumn(4, Qt.DescendingOrder)
            self.table.selectRow(0)

    def _apply_filter(self) -> None:
        refilter(self.proxy, text=self.filter.text().strip().lower(), only_varies=self.only.isChecked())

    def _clear_detail(self) -> None:
        clear_layout(self.detail_list)
        self.detail_hint.show()

    def _on_select(self, *_args) -> None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            self._clear_detail()
            return
        src = self.proxy.mapToSource(rows[0])
        g = self.model.groups[src.row()]
        clear_layout(self.detail_list)
        self.detail_hint.hide()
        pal = theme.current()
        head = QHBoxLayout()
        head.addWidget(label(g.label, "SectionTitle"), 1)
        head.addWidget(Pill(tr("metrics.consistent") if g.consistent else f"{tr('metrics.varies')} · {g.spread_percent:g}%",
                            "ok" if g.consistent else "medium"))
        self.detail_list.addLayout(head)
        self.detail_list.addWidget(label(tr("metrics.detail.hint"), "Faint", wrap=True))
        values = [o.base_value for o in g.occurrences]
        mode = max(set(values), key=values.count)
        for o in g.occurrences:
            card = QFrame()
            card.setObjectName("ValueBox")
            cl = QVBoxLayout(card)
            cl.setContentsMargins(12, 8, 10, 8)
            cl.setSpacing(3)
            top = QHBoxLayout()
            top.setSpacing(8)
            top.addWidget(TypeBadge(os.path.splitext(o.doc_name)[1]))
            nm = label(bidi(o.doc_name), "Strong")
            nm.setToolTip(o.doc_path)
            top.addWidget(nm, 1)
            val = label(report._val(o.value_text, o.value, o.unit), "ValueBig")
            if not g.consistent and o.base_value != mode:
                val.setStyleSheet(f"color: {pal.amber};")
            top.addWidget(val)
            cl.addLayout(top)
            when = datetime.fromtimestamp(o.doc_mtime).strftime("%Y-%m-%d") if o.doc_mtime else ""
            meta = format_location(o.location) + (f" · {tr('metrics.modified', date=when)}" if when else "")
            cl.addWidget(label(meta, "Faint"))
            cl.addWidget(label(o.snippet, "Muted", wrap=True, selectable=True))
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(button(tr("search.open"), "open", "Subtle", on_click=lambda p=o.doc_path: self._open(p)))
            cl.addLayout(row)
            self.detail_list.addWidget(card)
        self.detail_list.addStretch(1)

    def _open(self, path: str) -> None:
        err = open_path(path)
        if err:
            self.win.toast(err, "error")

    def _export(self) -> None:
        if not self.model.groups:
            return
        default = str(paths.documents_dir() / "NexusGraph metrics.csv")
        path, _ = QFileDialog.getSaveFileName(self, tr("metrics.export"), default, "CSV (*.csv)")
        if not path:
            return
        if not path.lower().endswith(".csv"):
            path += ".csv"
        try:
            report.save_text(path, report.metrics_csv(self.model.groups, tr, format_location))
        except OSError as exc:
            self.win.toast(tr("toast.export_failed", err=exc.strerror or str(exc)), "error")
            return
        self.win.toast(tr("radar.export.saved", path=os.path.basename(path)), "success", tr("search.open"),
                       lambda: open_path(path))
