"""Knowledge Map page."""
from __future__ import annotations

import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QLineEdit, QSplitter, QStackedWidget, QVBoxLayout, QWidget

from ... import paths
from ...core.graph import build_graph
from ...core.models import GraphNode
from ...i18n import tr
from .. import icons, theme
from ..graph_view import GraphView
from ..widgets import Card, EmptyState, Pill, TypeBadge, bidi, button, display_path, clear_layout, label, open_path, show_in_folder, tool_button
from ..workers import run_in_background
from . import Page, alive


class GraphPage(Page):
    def __init__(self, win):
        super().__init__(win, tr("graph.title"), tr("graph.subtitle"), scroll=False)
        pal = theme.current()
        bar = QHBoxLayout()
        bar.setSpacing(8)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr("graph.filter"))
        self.filter.setAccessibleName(tr("graph.filter"))
        self.filter.setClearButtonEnabled(True)
        self.filter.addAction(icons.icon("search"), QLineEdit.LeadingPosition)
        self.filter.setMaximumWidth(360)
        self.filter.textChanged.connect(lambda t: self.view.highlight(t))
        bar.addWidget(self.filter, 1)
        for text, color in ((tr("graph.legend.doc"), pal.doc_node), (tr("graph.legend.concept"), pal.concept_node)):
            dot = QLabel()
            dot.setPixmap(icons.pixmap("doc_node", color, 14))
            bar.addWidget(dot)
            bar.addWidget(label(text, "Muted"))
            bar.addSpacing(6)
        bar.addStretch(1)
        self.count_label = label("", "Faint")
        bar.addWidget(self.count_label)
        bar.addWidget(tool_button("zoom_out", tr("graph.zoom_out"), lambda: self.view.zoom(1 / 1.2)))
        bar.addWidget(tool_button("zoom_in", tr("graph.zoom_in"), lambda: self.view.zoom(1.2)))
        bar.addWidget(tool_button("fit", tr("graph.fit"), lambda: self.view.fit()))
        bar.addWidget(button(tr("graph.export"), "image", on_click=self._export))
        self.body.addLayout(bar)

        self.view = GraphView()
        self.view.node_selected.connect(self._show_details)
        self.details = Card(name="Card")
        self.details.setMinimumWidth(280)
        self.details.setMaximumWidth(380)
        self.details_layout = QVBoxLayout()
        self.details_layout.setSpacing(8)
        self.details.body.addLayout(self.details_layout)
        self.details.body.addStretch(1)
        split = QSplitter(Qt.Horizontal)
        split.addWidget(self.view)
        split.addWidget(self.details)
        split.setStretchFactor(0, 4)
        split.setStretchFactor(1, 1)
        split.setChildrenCollapsible(False)
        self.stack = QStackedWidget()
        self.stack.addWidget(split)
        self.empty = EmptyState("graph", tr("graph.empty"), tr("graph.empty_body"),
                                [button(tr("library.add_folder"), "folder_plus", "Primary", on_click=self.win.choose_folder)])
        self.stack.addWidget(self.empty)
        self.body.addWidget(self.stack, 1)
        self._token = 0
        self._pick_hint()

    def _pick_hint(self) -> None:
        clear_layout(self.details_layout)
        self.details_layout.addWidget(label(tr("graph.pick"), "Muted", wrap=True))

    def populate(self) -> None:
        self._token += 1
        token = self._token
        db = self.c.db
        maxc = self.c.settings.graph_max_concepts

        def work():
            return build_graph(db, maxc)

        def done(res):
            if not alive(self) or token != self._token:
                return
            nodes, edges = res
            if not nodes:
                self.stack.setCurrentIndex(1)
                self.count_label.setText("")
                return
            self.stack.setCurrentIndex(0)
            self.view.set_graph(nodes, edges)
            docs = sum(1 for n in nodes if n.node_type == "document")
            self.count_label.setText(f"{tr('library.documents')}: {docs} · {tr('graph.topics_count')}: {len(nodes) - docs}")
            self._pick_hint()

        run_in_background(work, done)

    def showEvent(self, e):  # noqa: N802
        super().showEvent(e)
        QTimer.singleShot(0, self.view.fit)

    def _show_details(self, node: GraphNode) -> None:
        clear_layout(self.details_layout)
        db = self.c.db
        if node.node_type == "document":
            doc_id = int(node.node_id.split(":", 1)[1])
            info = db.get_document(doc_id)
            top = QHBoxLayout()
            top.addWidget(TypeBadge(os.path.splitext(node.label)[1]))
            top.addWidget(label(bidi(node.label), "SectionTitle", wrap=True), 1)
            self.details_layout.addLayout(top)
            if info:
                p = label(display_path(info.path), "Faint", wrap=True, selectable=True)
                self.details_layout.addWidget(p)
            self.details_layout.addWidget(label(tr("graph.doc.topics"), "Strong"))
            wrap = QWidget()
            flow = QVBoxLayout(wrap)
            flow.setContentsMargins(0, 0, 0, 0)
            flow.setSpacing(4)
            for lbl, freq in db.doc_top_concepts(doc_id, 12):
                row = QHBoxLayout()
                row.addWidget(label(lbl), 1)
                row.addWidget(Pill(str(freq), "neutral"))
                flow.addLayout(row)
            self.details_layout.addWidget(wrap)
            btns = QHBoxLayout()
            btns.addWidget(button(tr("search.open"), "open", on_click=lambda: self._err(open_path(node.path))))
            btns.addWidget(button(tr("search.show"), "folder", "Subtle", on_click=lambda: self._err(show_in_folder(node.path))))
            btns.addStretch(1)
            self.details_layout.addLayout(btns)
        else:
            key = node.meta
            self.details_layout.addWidget(label(node.label, "SectionTitle", wrap=True))
            docs = db.docs_with_concept(key)
            self.details_layout.addWidget(label(tr("graph.concept.docs", n=len(docs)), "Muted"))
            for doc_id, name, path, freq in docs[:20]:
                row = QHBoxLayout()
                row.setSpacing(8)
                row.addWidget(TypeBadge(os.path.splitext(name)[1]))
                b = button(bidi(name), kind="Link", on_click=lambda i=doc_id: self.view.select_node(f"doc:{i}"))
                b.setToolTip(path)
                row.addWidget(b, 1)
                row.addWidget(Pill(str(freq), "neutral"))
                self.details_layout.addLayout(row)
            self.details_layout.addWidget(button(tr("graph.search_concept"), "search", "Primary",
                                                 on_click=lambda: (self.win.goto(1), self.win.pages[1].run_query(node.label))))

    def _err(self, msg) -> None:
        if msg:
            self.win.toast(msg, "error")

    def _export(self) -> None:
        if not self.view.nodes:
            return
        default = str(paths.documents_dir() / "NexusGraph knowledge map.png")
        path, _ = QFileDialog.getSaveFileName(self, tr("graph.export"), default, "PNG (*.png)")
        if not path:
            return
        if not path.lower().endswith(".png"):
            path += ".png"
        if self.view.export_image(path):
            self.win.toast(tr("graph.exported", path=os.path.basename(path)), "success", tr("search.open"), lambda: open_path(path))
        else:
            self.win.toast(tr("toast.export_failed", err=os.path.basename(path)), "error")
