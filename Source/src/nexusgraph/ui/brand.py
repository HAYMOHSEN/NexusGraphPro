"""NexusGraph Pro logo, drawn with QPainter so every size stays crisp.

Concept: three linked knowledge nodes inside a radar ring; the amber node is the
"contradiction" the radar has picked up.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap, QRadialGradient

TEAL = "#2DD4BF"
TEAL_DEEP = "#0F766E"
INK_TOP = "#123A44"
INK_BOTTOM = "#0A1A22"
AMBER = "#F59E0B"
WHITE = "#F4FBFA"


def draw_logo(p: QPainter, rect: QRectF, tile: bool = True, on_dark: bool = True) -> None:
    """Draw the mark inside ``rect`` (square). ``tile`` adds the rounded background."""
    p.save()
    p.setRenderHint(QPainter.Antialiasing, True)
    s = min(rect.width(), rect.height())
    ox = rect.x() + (rect.width() - s) / 2
    oy = rect.y() + (rect.height() - s) / 2

    def P(x: float, y: float) -> QPointF:
        return QPointF(ox + x * s, oy + y * s)

    if tile:
        path = QPainterPath()
        path.addRoundedRect(QRectF(ox, oy, s, s), s * 0.225, s * 0.225)
        g = QLinearGradient(P(0.1, 0.0), P(0.9, 1.0))
        g.setColorAt(0.0, QColor(INK_TOP))
        g.setColorAt(1.0, QColor(INK_BOTTOM))
        p.fillPath(path, QBrush(g))
        glow = QRadialGradient(P(0.70, 0.36), s * 0.55)
        glow.setColorAt(0.0, QColor(45, 212, 191, 70))
        glow.setColorAt(1.0, QColor(45, 212, 191, 0))
        p.fillPath(path, QBrush(glow))
        light_nodes = True
    else:
        light_nodes = on_dark

    node_light = QColor(WHITE) if light_nodes else QColor(INK_TOP)
    line = QColor(TEAL) if light_nodes else QColor(TEAL_DEEP)
    ring = QColor(TEAL) if light_nodes else QColor(TEAL_DEEP)

    small = s < 40  # simplified mark for 16-32 px icons: no ring, bolder strokes
    a = P(0.28, 0.31) if small else P(0.30, 0.33)
    b = P(0.29, 0.71) if small else P(0.31, 0.70)
    c = P(0.70, 0.50) if small else P(0.69, 0.50)
    if not small:
        # radar ring around the amber node
        ring_pen = QPen(ring, s * 0.035)
        ring_pen.setCapStyle(Qt.RoundCap)
        p.setPen(ring_pen)
        p.setBrush(Qt.NoBrush)
        r = s * 0.20
        p.drawArc(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), 35 * 16, 110 * 16)
        p.drawArc(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), 215 * 16, 110 * 16)
    # links
    link_pen = QPen(line, s * (0.075 if small else 0.045))
    link_pen.setCapStyle(Qt.RoundCap)
    p.setPen(link_pen)
    p.drawLine(a, b)
    p.drawLine(a, c)
    p.drawLine(b, c)
    # nodes
    p.setPen(Qt.NoPen)
    p.setBrush(node_light)
    for pt, rad in ((a, 0.11 if small else 0.085), (b, 0.11 if small else 0.085)):
        p.drawEllipse(pt, s * rad, s * rad)
    p.setBrush(QColor(AMBER))
    p.drawEllipse(c, s * (0.15 if small else 0.105), s * (0.15 if small else 0.105))
    if not small:
        p.setBrush(QColor(INK_BOTTOM) if light_nodes else QColor(WHITE))
        p.drawEllipse(c, s * 0.038, s * 0.038)
    p.restore()


def logo_pixmap(size: int, tile: bool = True, on_dark: bool = True, dpr: float = 1.0) -> QPixmap:
    px = QPixmap(int(size * dpr), int(size * dpr))
    px.fill(Qt.transparent)
    p = QPainter(px)
    draw_logo(p, QRectF(0, 0, size * dpr, size * dpr), tile=tile, on_dark=on_dark)
    p.end()
    px.setDevicePixelRatio(dpr)
    return px


def app_icon() -> QIcon:
    ic = QIcon()
    for sz in (16, 20, 24, 32, 40, 48, 64, 128, 256):
        ic.addPixmap(logo_pixmap(sz))
    return ic
