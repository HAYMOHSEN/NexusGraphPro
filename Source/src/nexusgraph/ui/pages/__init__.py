"""Application pages."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

try:
    from shiboken6 import isValid as _is_valid
except Exception:  # pragma: no cover
    def _is_valid(obj) -> bool:  # type: ignore[misc]
        return obj is not None

from ..widgets import PageHeader


def alive(widget) -> bool:
    """False once Qt has deleted the widget (e.g. after a language switch)."""
    try:
        return widget is not None and _is_valid(widget)
    except Exception:
        return False


def refilter(proxy, **attrs) -> None:
    """Change filter parameters of a QSortFilterProxyModel subclass and re-filter (Qt 6.9+ API when available)."""
    if hasattr(proxy, "beginFilterChange"):
        proxy.beginFilterChange()
        for k, v in attrs.items():
            setattr(proxy, k, v)
        proxy.endFilterChange()
    else:
        for k, v in attrs.items():
            setattr(proxy, k, v)
        proxy.invalidateFilter()


class Page(QWidget):
    def __init__(self, win, title: str, subtitle: str = "", actions=(), scroll: bool = True):
        super().__init__()
        self.win = win
        self.c = win.c
        self._dirty = True
        outer = QVBoxLayout(self)
        outer.setContentsMargins(34, 26, 34, 18)
        outer.setSpacing(16)
        self.header = PageHeader(title, subtitle, actions)
        outer.addWidget(self.header)
        if scroll:
            area = QScrollArea()
            area.setWidgetResizable(True)
            area.setFrameShape(QFrame.NoFrame)
            area.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
            inner = QWidget()
            self.body = QVBoxLayout(inner)
            self.body.setContentsMargins(0, 0, 6, 10)
            self.body.setSpacing(16)
            area.setWidget(inner)
            outer.addWidget(area, 1)
            self.scroll_area = area
        else:
            self.body = outer
            self.scroll_area = None

    def mark_dirty(self, visible: bool = False) -> None:
        self._dirty = True
        if visible:
            self.refresh()

    def on_shown(self) -> None:
        if self._dirty:
            self.refresh()

    def refresh(self) -> None:
        self._dirty = False
        self.populate()

    def populate(self) -> None:  # pragma: no cover - overridden
        pass
