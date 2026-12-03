"""Interactive knowledge-map view (QGraphicsView): drag nodes, zoom at cursor, hover to focus."""
from __future__ import annotations

import math
from typing import Dict, List, Optional, Set

from PySide6.QtCore import QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QImage, QPainter, QPen
from PySide6.QtWidgets import (
    QStyle,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsScene,
    QGraphicsSimpleTextItem,
    QGraphicsView,
)

from ..core.models import GraphEdge, GraphNode
from . import theme


class EdgeItem(QGraphicsLineItem):
    def __init__(self, a: "NodeItem", b: "NodeItem", weight: float):
        super().__init__()
        self.a, self.b = a, b
        self.weight = weight
        self.setZValue(-1)
        self.set_state("normal")
        self.update_pos()

    def set_state(self, state: str) -> None:
        pal = theme.current()
        c = QColor(pal.graph_edge)
        width = 1.0 + min(2.5, math.log1p(self.weight) * 0.6)
        if state == "dim":
            c.setAlpha(28)
        elif state == "focus":
            c = QColor(pal.accent)
            width += 0.8
        else:
            c.setAlpha(150)
        pen = QPen(c, width)
        pen.setCapStyle(Qt.RoundCap)
        self.setPen(pen)

    def update_pos(self) -> None:
        self.setLine(self.a.pos().x(), self.a.pos().y(), self.b.pos().x(), self.b.pos().y())


class NodeItem(QGraphicsEllipseItem):
    def __init__(self, view: "GraphView", node: GraphNode, radius: float):
        super().__init__(-radius, -radius, 2 * radius, 2 * radius)
        self.view = view
        self.node = node
        self.radius = radius
        self.edges: List[EdgeItem] = []
        self.neighbors: Set["NodeItem"] = set()
        self.setFlags(QGraphicsItem.ItemIsMovable | QGraphicsItem.ItemSendsGeometryChanges | QGraphicsItem.ItemIsSelectable)
        self.setAcceptHoverEvents(True)
        self.setCursor(Qt.PointingHandCursor)
        self.setToolTip(node.label if node.node_type == "concept" else f"{node.label}\n{node.path}")
        pal = theme.current()
        is_doc = node.node_type == "document"
        self.base_color = QColor(pal.doc_node if is_doc else pal.concept_node)
        self.text = QGraphicsSimpleTextItem("\u200e" + self._short(node.label), self)
        f = QFont()
        f.setFamilies(["Segoe UI Variable Text", "Segoe UI", "Inter", "Noto Sans Arabic"])
        f.setPointSizeF(9.5 if is_doc else 8.8)
        f.setBold(is_doc)
        self.text.setFont(f)
        self.text.setBrush(QBrush(QColor(pal.text if is_doc else pal.text2)))
        br = self.text.boundingRect()
        self.text.setPos(radius + 5, -br.height() / 2)
        self.setZValue(2 if is_doc else 1)
        self.set_state("normal")

    @staticmethod
    def _short(text: str) -> str:
        return text if len(text) <= 28 else text[:26] + "…"

    def set_state(self, state: str) -> None:
        pal = theme.current()
        c = QColor(self.base_color)
        border = QColor(pal.surface)
        opacity = 1.0
        if state == "dim":
            opacity = 0.22
        elif state in ("focus", "match"):
            border = QColor(pal.text)
        if self.isSelected():
            border = QColor(pal.text)
        self.setOpacity(opacity)
        self.setBrush(QBrush(c))
        self.setPen(QPen(border, 2.4 if state in ("focus", "match") or self.isSelected() else 1.6))

    def paint(self, painter, option, widget=None):
        option.state &= ~QStyle.State_Selected  # no dashed selection box; selection is shown by the outline
        super().paint(painter, option, widget)

    def itemChange(self, change, value):  # noqa: N802
        if change == QGraphicsItem.ItemPositionHasChanged:
            for e in self.edges:
                e.update_pos()
        elif change == QGraphicsItem.ItemSelectedHasChanged:
            self.set_state("normal")
            if self.isSelected():
                self.view.node_selected.emit(self.node)
        return super().itemChange(change, value)

    def hoverEnterEvent(self, e):  # noqa: N802
        self.view.focus_node(self)
        super().hoverEnterEvent(e)

    def hoverLeaveEvent(self, e):  # noqa: N802
        self.view.focus_node(None)
        super().hoverLeaveEvent(e)


class GraphView(QGraphicsView):
    node_selected = Signal(object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene_ = QGraphicsScene(self)
        self.setScene(self.scene_)
        self.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorViewCenter)
        self.setViewportUpdateMode(QGraphicsView.SmartViewportUpdate)
        self.setLayoutDirection(Qt.LeftToRight)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor(theme.current().graph_bg)))
        self.nodes: Dict[str, NodeItem] = {}
        self.edges: List[EdgeItem] = []
        self._highlight = ""
        self.setAccessibleName("Knowledge map")

    def set_graph(self, nodes: List[GraphNode], edges: List[GraphEdge]) -> None:
        self.scene_.clear()
        self.nodes.clear()
        self.edges.clear()
        for n in nodes:
            if n.node_type == "document":
                r = 13.0 + min(10.0, n.weight * 1.4)
            else:
                r = 6.0 + min(9.0, n.weight * 1.6)
            item = NodeItem(self, n, r)
            item.setPos(QPointF(n.x, n.y))
            self.scene_.addItem(item)
            self.nodes[n.node_id] = item
        for e in edges:
            a, b = self.nodes.get(e.source), self.nodes.get(e.target)
            if a is None or b is None:
                continue
            edge = EdgeItem(a, b, e.weight)
            self.scene_.addItem(edge)
            a.edges.append(edge)
            b.edges.append(edge)
            a.neighbors.add(b)
            b.neighbors.add(a)
            self.edges.append(edge)
        rect = self.scene_.itemsBoundingRect().adjusted(-400, -400, 400, 400)
        self.scene_.setSceneRect(rect)
        self.fit()
        if self._highlight:
            self.highlight(self._highlight)

    def fit(self) -> None:
        if not self.nodes:
            return
        rect = self.scene_.itemsBoundingRect().adjusted(-50, -40, 120, 40)
        self.fitInView(rect, Qt.KeepAspectRatio)
        if self.transform().m11() > 1.6:
            self.resetTransform()
            self.scale(1.6, 1.6)
            self.centerOn(rect.center())

    def zoom(self, factor: float) -> None:
        current = self.transform().m11()
        if (current < 0.08 and factor < 1) or (current > 6 and factor > 1):
            return
        self.scale(factor, factor)

    def wheelEvent(self, event):  # noqa: N802
        delta = event.angleDelta().y()
        if delta:
            self.zoom(1.15 if delta > 0 else 1 / 1.15)
        event.accept()

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() in (Qt.Key_Plus, Qt.Key_Equal):
            self.zoom(1.15)
        elif event.key() == Qt.Key_Minus:
            self.zoom(1 / 1.15)
        elif event.key() == Qt.Key_0:
            self.fit()
        else:
            super().keyPressEvent(event)

    def focus_node(self, item: Optional[NodeItem]) -> None:
        if item is None:
            if self._highlight:
                self.highlight(self._highlight)
                return
            for n in self.nodes.values():
                n.set_state("normal")
            for e in self.edges:
                e.set_state("normal")
            return
        keep = {item} | item.neighbors
        for n in self.nodes.values():
            n.set_state("focus" if n is item else ("normal" if n in keep else "dim"))
        for e in self.edges:
            e.set_state("focus" if (e.a is item or e.b is item) else "dim")

    def highlight(self, text: str) -> int:
        self._highlight = text.strip().lower()
        if not self._highlight:
            self.focus_node(None)
            return 0
        matches = [n for n in self.nodes.values() if self._highlight in n.node.label.lower()]
        keep: Set[NodeItem] = set(matches)
        for m in matches:
            keep |= m.neighbors
        for n in self.nodes.values():
            n.set_state("match" if n in matches else ("normal" if n in keep else "dim"))
        for e in self.edges:
            e.set_state("focus" if (e.a in matches or e.b in matches) else "dim")
        if len(matches) == 1:
            self.centerOn(matches[0])
        return len(matches)

    def select_node(self, node_id: str) -> None:
        item = self.nodes.get(node_id)
        if item is not None:
            self.scene_.clearSelection()
            item.setSelected(True)
            self.centerOn(item)

    def export_image(self, path: str) -> bool:
        rect = self.scene_.itemsBoundingRect().adjusted(-40, -40, 160, 40)
        scale = 2.0
        img = QImage(int(rect.width() * scale), int(rect.height() * scale), QImage.Format_ARGB32_Premultiplied)
        img.fill(QColor(theme.current().graph_bg))
        p = QPainter(img)
        p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
        self.scene_.render(p, QRectF(0, 0, img.width(), img.height()), rect)
        p.end()
        return img.save(path)
