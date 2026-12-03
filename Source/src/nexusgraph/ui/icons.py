"""Original line-icon set (24×24 SVG paths), tinted to the active theme at runtime."""
from __future__ import annotations

import math
from functools import lru_cache
from typing import Optional

from PySide6.QtCore import QByteArray, QRectF, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from . import theme


def _gear_path() -> str:
    pts = []
    teeth = 8
    r_out, r_in = 9.6, 7.4
    for i in range(teeth):
        c = 2 * math.pi * i / teeth
        for da, r in ((-0.30, r_in), (-0.17, r_out), (0.17, r_out), (0.30, r_in)):
            a = c + da
            pts.append((12 + r * math.cos(a), 12 + r * math.sin(a)))
    d = "M" + " L".join(f"{x:.2f} {y:.2f}" for x, y in pts) + " Z"
    return f'<path d="{d}"/><circle cx="12" cy="12" r="3"/>'


_ICONS = {
    "home": '<path d="M3.5 10.5 12 3.5l8.5 7"/><path d="M5.5 9v11h5v-6h3v6h5V9"/>',
    "search": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/>',
    "radar": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="4.5"/><path d="M12 12 18 6"/>'
             '<circle cx="12" cy="12" r="1.3" fill="currentColor"/>',
    "metrics": '<path d="M4 20h16"/><path d="M7 16.5v-5"/><path d="M12 16.5v-10"/><path d="M17 16.5V9"/>',
    "graph": '<circle cx="6" cy="6.5" r="2.4"/><circle cx="18" cy="7" r="2.4"/><circle cx="12" cy="18" r="2.4"/>'
             '<path d="M8.4 6.6 15.6 6.9"/><path d="M7.2 8.6l3.7 7.2"/><path d="M16.8 9.1l-3.7 6.8"/>',
    "library": '<path d="M3.5 7A2.5 2.5 0 0 1 6 4.5h3.5l2 2H18A2.5 2.5 0 0 1 20.5 9v8.5A2.5 2.5 0 0 1 18 20H6'
               'a2.5 2.5 0 0 1-2.5-2.5z"/>',
    "settings": _gear_path(),
    "help": '<circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.6"/>'
            '<circle cx="12" cy="16.8" r=".95" fill="currentColor" stroke="none"/>',
    "info": '<circle cx="12" cy="12" r="8.5"/><path d="M12 11v5.5"/><circle cx="12" cy="7.8" r=".95" fill="currentColor" stroke="none"/>',
    "folder_plus": '<path d="M3.5 7A2.5 2.5 0 0 1 6 4.5h3.5l2 2H18A2.5 2.5 0 0 1 20.5 9v8.5A2.5 2.5 0 0 1 18 20H6'
                   'a2.5 2.5 0 0 1-2.5-2.5z"/><path d="M12 10.5v6M9 13.5h6"/>',
    "folder": '<path d="M3.5 7A2.5 2.5 0 0 1 6 4.5h3.5l2 2H18A2.5 2.5 0 0 1 20.5 9v8.5A2.5 2.5 0 0 1 18 20H6'
              'a2.5 2.5 0 0 1-2.5-2.5z"/><path d="M3.5 10h17"/>',
    "file_plus": '<path d="M14 3.5H7.5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8z"/><path d="M14 3.5V8h4.5"/>'
                 '<path d="M12 11v6M9 14h6"/>',
    "file": '<path d="M14 3.5H7.5a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2V8z"/><path d="M14 3.5V8h4.5"/>'
            '<path d="M9 13h6M9 16.5h4"/>',
    "refresh": '<path d="M19.5 11a7.5 7.5 0 1 0-2.2 5.5"/><path d="M19.5 4.5V11H13"/>',
    "open": '<path d="M14 4.5h5.5V10"/><path d="M19.5 4.5 11 13"/><path d="M17.5 14v4a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2v-9'
            'a2 2 0 0 1 2-2h4"/>',
    "copy": '<rect x="8.5" y="8.5" width="11" height="11" rx="2"/><path d="M15.5 8.5V6.5a2 2 0 0 0-2-2h-7a2 2 0 0 0-2 2v7'
            'a2 2 0 0 0 2 2h2"/>',
    "trash": '<path d="M4.5 7h15"/><path d="M10 11v6M14 11v6"/><path d="M6.5 7l.8 11.5a2 2 0 0 0 2 1.5h5.4a2 2 0 0 0 2-1.5'
             'L17.5 7"/><path d="M9.5 7V4.5h5V7"/>',
    "export": '<path d="M12 4v11"/><path d="m7.5 10.5 4.5 4.5 4.5-4.5"/><path d="M5 19.5h14"/>',
    "close": '<path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/>',
    "check": '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    "check_circle": '<circle cx="12" cy="12" r="8.5"/><path d="m8.2 12.3 2.6 2.6 5-5.3"/>',
    "alert": '<path d="M12 4 2.8 19.5h18.4z"/><path d="M12 10v4.3"/><circle cx="12" cy="17" r=".95" fill="currentColor" stroke="none"/>',
    "alert_circle": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5v5.5"/><circle cx="12" cy="16.3" r=".95" fill="currentColor" stroke="none"/>',
    "pause": '<path d="M9 6v12M15 6v12"/>',
    "play": '<path d="M8 5.5v13l10.5-6.5z"/>',
    "stop": '<rect x="6.5" y="6.5" width="11" height="11" rx="2"/>',
    "zoom_in": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/><path d="M11 8v6M8 11h6"/>',
    "zoom_out": '<circle cx="11" cy="11" r="6.5"/><path d="m20 20-4.2-4.2"/><path d="M8 11h6"/>',
    "fit": '<path d="M4.5 9V4.5H9M19.5 9V4.5H15M4.5 15v4.5H9M19.5 15v4.5H15"/>',
    "image": '<rect x="3.5" y="5" width="17" height="14" rx="2"/><circle cx="9" cy="10" r="1.7"/><path d="m20.5 16-4.8-4.8L7.5 19"/>',
    "paste": '<rect x="5.5" y="4.5" width="13" height="16" rx="2"/><path d="M9 4.5h6v3H9z"/><path d="M9 12h6M9 15.5h4"/>',
    "sun": '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4'
           'M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4"/>',
    "moon": '<path d="M19.5 14.5A7.5 7.5 0 0 1 9.5 4.5a7.5 7.5 0 1 0 10 10z"/>',
    "sparkle": '<path d="M12 3.5l1.9 5.1 5.1 1.9-5.1 1.9L12 17.5l-1.9-5.1L5 10.5l5.1-1.9z"/><path d="M18.5 16v4M16.5 18h4"/>',
    "shield": '<path d="M12 3.5 5 6.5v5c0 4.3 2.9 7.8 7 9.5 4.1-1.7 7-5.2 7-9.5v-5z"/><path d="m9 12 2.2 2.2 4-4.2"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "chevron": '<path d="m9.5 6 6 6-6 6"/>',
    "eye_off": '<path d="M3.5 3.5l17 17"/><path d="M10.5 6.2A9 9 0 0 1 12 6c5 0 8.2 4.3 9.2 6-.5.8-1.5 2.2-3 3.5"/>'
               '<path d="M6.8 7.7C4.9 8.9 3.6 10.8 2.8 12c1 1.7 4.2 6 9.2 6 1.4 0 2.7-.3 3.8-.9"/>',
    "filter": '<path d="M4 5.5h16l-6 7.2v6.3l-4-1.8v-4.5z"/>',
    "mail": '<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="m4 7 8 6 8-6"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8.5 10.5V8a3.5 3.5 0 0 1 7 0v2.5"/>',
    "keyboard": '<rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h.01M10.5 10h.01M14 10h.01M17.5 10h.01M8 14h8"/>',
    "doc_node": '<circle cx="12" cy="12" r="7" fill="currentColor" stroke="none"/>',
}


def svg_markup(name: str, color: str, stroke: float = 1.75) -> str:
    body = _ICONS.get(name, _ICONS["info"]).replace("currentColor", color)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
        f'stroke-width="{stroke}" stroke-linecap="round" stroke-linejoin="round">{body}</svg>'
    )


@lru_cache(maxsize=512)
def _pixmap(name: str, color: str, size: int, dpr: float) -> QPixmap:
    px = QPixmap(int(size * dpr), int(size * dpr))
    px.fill(Qt.transparent)
    renderer = QSvgRenderer(QByteArray(svg_markup(name, color).encode("utf-8")))
    p = QPainter(px)
    p.setRenderHint(QPainter.Antialiasing)
    renderer.render(p, QRectF(0, 0, size * dpr, size * dpr))
    p.end()
    px.setDevicePixelRatio(dpr)
    return px


def icon(name: str, color: Optional[str] = None, size: int = 20, active_color: Optional[str] = None) -> QIcon:
    pal = theme.current()
    color = color or pal.text2
    ic = QIcon()
    for dpr in (1.0, 1.5, 2.0):
        ic.addPixmap(_pixmap(name, color, size, dpr), QIcon.Normal, QIcon.Off)
        if active_color:
            ic.addPixmap(_pixmap(name, active_color, size, dpr), QIcon.Normal, QIcon.On)
            ic.addPixmap(_pixmap(name, active_color, size, dpr), QIcon.Active, QIcon.On)
        ic.addPixmap(_pixmap(name, pal.text3, size, dpr), QIcon.Disabled, QIcon.Off)
    return ic


def pixmap(name: str, color: str, size: int = 20, dpr: float = 2.0) -> QPixmap:
    return _pixmap(name, color, size, dpr)


ICON_SIZE = QSize(18, 18)
