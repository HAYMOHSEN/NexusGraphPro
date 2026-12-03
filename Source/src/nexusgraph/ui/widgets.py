"""Reusable UI building blocks."""
from __future__ import annotations

import logging
import os
import subprocess
import sys
from typing import Callable, Iterable, List, Optional

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QRectF, QSize, Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QColor, QDesktopServices, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QLayout,
    QPushButton,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from .. import i18n
from ..i18n import tr
from . import icons, theme

logger = logging.getLogger(__name__)


def clear_layout(layout: QLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())


def label(text: str = "", name: str = "", wrap: bool = False, rich: bool = False, selectable: bool = False) -> QLabel:
    lb = QLabel(text)
    if name:
        lb.setObjectName(name)
    lb.setWordWrap(wrap)
    lb.setTextFormat(Qt.RichText if rich else Qt.PlainText)
    if selectable:
        lb.setTextInteractionFlags(Qt.TextSelectableByMouse)
    return lb


def bidi(text: str) -> str:
    """Give a file name the paragraph direction of the UI (Arabic names in an English UI and vice versa)."""
    return ("\u200f" if i18n.is_rtl() else "\u200e") + text


def button(text: str, icon_name: str = "", kind: str = "", tooltip: str = "", on_click: Optional[Callable] = None) -> QPushButton:
    b = QPushButton(text.replace("&", "&&"))
    if kind:
        b.setObjectName(kind)
    if icon_name:
        pal = theme.current()
        color = pal.accent_text if kind == "Primary" else (pal.danger if kind == "Danger" else pal.text2)
        b.setIcon(icons.icon(icon_name, color=color))
        b.setIconSize(QSize(16, 16))
    if tooltip:
        b.setToolTip(tooltip)
    b.setCursor(Qt.PointingHandCursor)
    b.setAccessibleName(text or tooltip)
    if on_click:
        b.clicked.connect(lambda _=False: on_click())
    return b


def tool_button(icon_name: str, tooltip: str, on_click: Optional[Callable] = None, size: int = 18) -> QToolButton:
    b = QToolButton()
    b.setIcon(icons.icon(icon_name, size=size))
    b.setIconSize(QSize(size, size))
    b.setToolTip(tooltip)
    b.setAccessibleName(tooltip)
    b.setCursor(Qt.PointingHandCursor)
    b.setAutoRaise(True)
    if on_click:
        b.clicked.connect(lambda _=False: on_click())
    return b


class ToggleSwitch(QCheckBox):
    """Fluent-style on/off switch (keyboard accessible: Space toggles, focus ring drawn)."""

    TRACK_W, TRACK_H = 40, 20

    def __init__(self, text: str = ""):
        super().__init__(text)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)

    def sizeHint(self):  # noqa: N802
        fm = QFontMetrics(self.font())
        w = self.TRACK_W + 4 + (10 + fm.horizontalAdvance(self.text()) if self.text() else 0)
        return QSize(w, max(self.TRACK_H + 6, fm.height() + 4))

    def minimumSizeHint(self):  # noqa: N802
        return self.sizeHint()

    def hitButton(self, pos):  # noqa: N802
        return self.rect().contains(pos)

    def paintEvent(self, _e):  # noqa: N802
        pal = theme.current()
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        rtl = self.layoutDirection() == Qt.RightToLeft
        y = (self.height() - self.TRACK_H) / 2
        x = self.width() - self.TRACK_W - 2 if rtl else 2
        track = QRectF(x, y, self.TRACK_W, self.TRACK_H)
        on = self.isChecked()
        enabled = self.isEnabled()
        if on:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(pal.accent if enabled else pal.border_strong))
        else:
            p.setPen(QColor(pal.text2 if enabled else pal.border_strong))
            p.setBrush(QColor(pal.surface))
        p.drawRoundedRect(track.adjusted(0.5, 0.5, -0.5, -0.5), self.TRACK_H / 2, self.TRACK_H / 2)
        knob_d = self.TRACK_H - 8
        kx = track.right() - knob_d - 4 if on != rtl else track.left() + 4
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(pal.accent_text if on else pal.text2))
        p.drawEllipse(QRectF(kx, y + 4, knob_d, knob_d))
        if self.hasFocus():
            pen = QColor(pal.text)
            p.setPen(pen)
            p.setBrush(Qt.NoBrush)
            p.drawRoundedRect(track.adjusted(-2.5, -2.5, 2.5, 2.5), self.TRACK_H / 2 + 2, self.TRACK_H / 2 + 2)
        if self.text():
            p.setPen(QColor(pal.text if enabled else pal.text3))
            tr_rect = self.rect().adjusted(0, 0, -(self.TRACK_W + 12), 0) if rtl else self.rect().adjusted(self.TRACK_W + 12, 0, 0, 0)
            p.drawText(tr_rect, (Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignVCenter, self.text())
        p.end()


class Divider(QFrame):
    def __init__(self):
        super().__init__()
        self.setObjectName("Divider")
        self.setFrameShape(QFrame.HLine)


class Card(QFrame):
    def __init__(self, title: str = "", name: str = "Card", margins: int = 18, spacing: int = 10):
        super().__init__()
        self.setObjectName(name)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(margins, margins - 2, margins, margins)
        self.body.setSpacing(spacing)
        if title:
            self.title_label = label(title, "SectionTitle")
            self.body.addWidget(self.title_label)


class Pill(QLabel):
    def __init__(self, text: str, tone: str = "neutral"):
        super().__init__(text)
        self.setObjectName("Pill")
        self.setProperty("tone", tone)
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)


def severity_pill(sev: str) -> Pill:
    tone = {"HIGH": "high", "MEDIUM": "medium", "LOW": "low", "OK": "ok"}.get(sev, "neutral")
    return Pill(tr(f"severity.{sev}"), tone)


class TypeBadge(QLabel):
    def __init__(self, ext: str):
        txt = (ext or "?").lstrip(".").upper()[:4]
        super().__init__(txt)
        self.setObjectName("TypeBadge")
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(f"background:{theme.type_color(ext)};")
        self.setFixedWidth(max(38, QFontMetrics(self.font()).horizontalAdvance(txt) + 14))
        self.setAccessibleName(txt)


class StatTile(QFrame):
    clicked = Signal()

    def __init__(self, label_text: str, icon_name: str, tone_color: str = ""):
        super().__init__()
        self.setObjectName("StatTile")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(16, 14, 16, 14)
        lay.setSpacing(12)
        pal = theme.current()
        ic = QLabel()
        ic.setPixmap(icons.pixmap(icon_name, tone_color or pal.accent, 22))
        ic.setFixedSize(40, 40)
        ic.setAlignment(Qt.AlignCenter)
        ic.setStyleSheet(f"background:{pal.surface2}; border-radius: 10px;")
        lay.addWidget(ic, 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(0)
        self.value = label("0", "StatValue")
        self.caption = label(label_text, "StatLabel")
        col.addWidget(self.value)
        col.addWidget(self.caption)
        lay.addLayout(col, 1)
        self.setAccessibleName(label_text)

    def set_value(self, v) -> None:
        self.value.setText(f"{v:,}" if isinstance(v, int) else str(v))
        self.setAccessibleDescription(self.value.text())

    def mousePressEvent(self, e):  # noqa: N802
        self.clicked.emit()
        super().mousePressEvent(e)


class EmptyState(QWidget):
    def __init__(self, icon_name: str, title: str, body: str = "", buttons: Iterable[QWidget] = ()):
        super().__init__()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 40, 24, 40)
        lay.setSpacing(10)
        lay.addStretch(1)
        pal = theme.current()
        ic = QLabel()
        ic.setPixmap(icons.pixmap(icon_name, pal.text3, 44))
        ic.setAlignment(Qt.AlignCenter)
        lay.addWidget(ic)
        t = label(title, "SectionTitle")
        t.setAlignment(Qt.AlignCenter)
        lay.addWidget(t)
        if body:
            b = label(body, "Muted", wrap=True)
            b.setAlignment(Qt.AlignCenter)
            b.setMaximumWidth(520)
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(b)
            row.addStretch(1)
            lay.addLayout(row)
        btns = list(buttons)
        if btns:
            row = QHBoxLayout()
            row.setSpacing(8)
            row.addStretch(1)
            for w in btns:
                row.addWidget(w)
            row.addStretch(1)
            lay.addSpacing(6)
            lay.addLayout(row)
        lay.addStretch(2)


class PageHeader(QWidget):
    def __init__(self, title: str, subtitle: str = "", actions: Iterable[QWidget] = ()):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        col = QVBoxLayout()
        col.setSpacing(2)
        self.title = label(title, "PageTitle")
        self.title.setAccessibleName(title)
        col.addWidget(self.title)
        if subtitle:
            self.subtitle = label(subtitle, "PageSubtitle", wrap=True)
            col.addWidget(self.subtitle)
        lay.addLayout(col, 1)
        for a in actions:
            lay.addWidget(a, 0, Qt.AlignBottom)


class InfoBar(QFrame):
    """Transient notification shown at the top of the content area."""

    closed = Signal()

    def __init__(self, parent: QWidget, text: str, tone: str = "info", action_text: str = "",
                 action: Optional[Callable] = None, timeout_ms: int = 5000):
        super().__init__(parent)
        self.setObjectName("InfoBar")
        self.setProperty("tone", tone)
        pal = theme.current()
        color = {"success": pal.success, "warning": pal.amber, "error": pal.danger, "info": pal.info}.get(tone, pal.info)
        icon_name = {"success": "check_circle", "warning": "alert", "error": "alert_circle"}.get(tone, "info")
        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 8, 10)
        lay.setSpacing(10)
        ic = QLabel()
        ic.setPixmap(icons.pixmap(icon_name, color, 18))
        lay.addWidget(ic, 0, Qt.AlignTop)
        msg = label(text, wrap=True)
        msg.setMinimumWidth(260)
        msg.setMaximumWidth(560)
        lay.addWidget(msg, 1)
        if action_text and action:
            b = button(action_text, kind="Subtle")

            def _go():
                action()
                self.dismiss()

            b.clicked.connect(_go)
            lay.addWidget(b)
        x = tool_button("close", tr("dialog.close"), self.dismiss, 14)
        lay.addWidget(x, 0, Qt.AlignTop)
        self.setAccessibleName(text)
        self.adjustSize()
        if timeout_ms > 0:
            QTimer.singleShot(timeout_ms, self.dismiss)
        self._effect = QGraphicsOpacityEffect(self)
        self.setGraphicsEffect(self._effect)
        self._anim = QPropertyAnimation(self._effect, b"opacity", self)
        self._anim.setDuration(160)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.OutCubic)
        self._anim.start()
        self._closing = False

    def dismiss(self) -> None:
        if self._closing:
            return
        self._closing = True
        try:
            self.hide()
            self.closed.emit()
            self.deleteLater()
        except RuntimeError:
            pass


class Toaster:
    """Stacks InfoBars at the top centre of a host widget."""

    def __init__(self, host: QWidget):
        self.host = host
        self.bars: List[InfoBar] = []

    def show(self, text: str, tone: str = "info", action_text: str = "", action: Optional[Callable] = None,
             timeout_ms: int = 5000) -> None:
        logger.info("Notice (%s): %s", tone, text)
        while len(self.bars) >= 3:
            self.bars[0].dismiss()
        bar = InfoBar(self.host, text, tone, action_text, action, timeout_ms)
        bar.closed.connect(lambda b=bar: self._remove(b))
        self.bars.append(bar)
        bar.show()
        bar.raise_()
        self.relayout()

    def _remove(self, bar: InfoBar) -> None:
        if bar in self.bars:
            self.bars.remove(bar)
        self.relayout()

    def relayout(self) -> None:
        y = 14
        for b in list(self.bars):
            try:
                b.adjustSize()
                w = min(max(b.sizeHint().width(), 360), max(360, self.host.width() - 60))
                b.resize(w, b.sizeHint().height())
                b.move((self.host.width() - w) // 2, y)
                y += b.height() + 8
            except RuntimeError:
                continue


# --------------------------------------------------------------------------- OS integration
def open_path(path: str) -> Optional[str]:
    """Open a file with its default app. Returns an error message or None."""
    if not os.path.exists(path):
        return tr("toast.missing", name=os.path.basename(path))
    try:
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(path)):
                return tr("toast.open_failed", err=os.path.basename(path))
    except OSError as exc:
        return tr("toast.open_failed", err=exc.strerror or str(exc))
    return None


def show_in_folder(path: str) -> Optional[str]:
    target = path if os.path.exists(path) else os.path.dirname(path)
    if not os.path.exists(target):
        return tr("toast.missing", name=os.path.basename(path))
    try:
        if sys.platform == "win32":
            if os.path.isfile(target):
                subprocess.Popen(f'explorer /select,"{os.path.normpath(target)}"')
            else:
                os.startfile(target)  # type: ignore[attr-defined]
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(target if os.path.isdir(target) else os.path.dirname(target)))
    except OSError as exc:
        return tr("toast.open_failed", err=exc.strerror or str(exc))
    return None


def display_path(path: str) -> str:
    """Path as shown to the user. NEXUSGRAPH_DISPLAY_PATH_MAP="src|dst" is only used by the
    screenshot tool so Store screenshots taken on a build machine show Windows-style paths."""
    mapping = os.environ.get("NEXUSGRAPH_DISPLAY_PATH_MAP", "")
    if mapping and "|" in mapping:
        src, dst = mapping.split("|", 1)
        if path.startswith(src):
            path = (dst + path[len(src):]).replace("/", "\\")
    return path


def citation(name: str, location: str) -> str:
    return f"{name} — {i18n.format_location(location)}"
