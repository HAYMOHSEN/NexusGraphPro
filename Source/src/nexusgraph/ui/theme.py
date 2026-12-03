"""Light and dark Fluent-inspired themes (palette tokens + generated Qt stylesheet)."""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QGuiApplication, QPalette
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Palette:
    name: str
    bg: str
    nav: str
    surface: str
    surface2: str
    hover: str
    border: str
    border_strong: str
    text: str
    text2: str
    text3: str
    accent: str
    accent_hover: str
    accent_text: str
    accent_soft: str
    amber: str
    amber_soft: str
    danger: str
    danger_soft: str
    success: str
    success_soft: str
    info: str
    info_soft: str
    graph_bg: str
    graph_edge: str
    doc_node: str
    concept_node: str
    scroll: str
    selection: str


LIGHT = Palette(
    name="light",
    bg="#F4F6F8",
    nav="#EBEFF3",
    surface="#FFFFFF",
    surface2="#F7F9FB",
    hover="#E3E9EF",
    border="#DCE3EA",
    border_strong="#C3CDD8",
    text="#14202B",
    text2="#4C5B6B",
    text3="#66727F",
    accent="#0F766E",
    accent_hover="#0B5F58",
    accent_text="#FFFFFF",
    accent_soft="#D7EFEC",
    amber="#9A4507",
    amber_soft="#FDEBD3",
    danger="#C42B1C",
    danger_soft="#FBE1DE",
    success="#0F7B45",
    success_soft="#DAF2E4",
    info="#1E5BB8",
    info_soft="#E1EAF9",
    graph_bg="#FBFCFD",
    graph_edge="#9FB1C2",
    doc_node="#0F766E",
    concept_node="#D97706",
    scroll="#C3CDD8",
    selection="#CDE9E5",
)

DARK = Palette(
    name="dark",
    bg="#0F151B",
    nav="#0B1015",
    surface="#161E26",
    surface2="#1B252F",
    hover="#22303C",
    border="#26333F",
    border_strong="#344555",
    text="#E7EDF3",
    text2="#A3B1BF",
    text3="#8593A0",
    accent="#2DB8A8",
    accent_hover="#45CDBC",
    accent_text="#05221F",
    accent_soft="#143A37",
    amber="#F5B041",
    amber_soft="#3A2A10",
    danger="#FF7A6E",
    danger_soft="#3D1A17",
    success="#4CD38A",
    success_soft="#12331F",
    info="#7AAEFF",
    info_soft="#16284A",
    graph_bg="#0C1217",
    graph_edge="#3C5366",
    doc_node="#2DB8A8",
    concept_node="#F5B041",
    scroll="#344555",
    selection="#1D4A45",
)

_current: Palette = LIGHT


def current() -> Palette:
    return _current


def system_prefers_dark() -> bool:
    try:
        hints = QGuiApplication.styleHints()
        scheme = hints.colorScheme()
        return scheme == Qt.ColorScheme.Dark
    except Exception:
        return False


def resolve(theme_setting: str) -> Palette:
    if theme_setting == "dark":
        return DARK
    if theme_setting == "light":
        return LIGHT
    return DARK if system_prefers_dark() else LIGHT


def base_font() -> QFont:
    f = QFont()
    f.setFamilies(["Segoe UI Variable Text", "Segoe UI", "Inter", "Noto Sans Arabic", "Noto Sans", "Tahoma"])
    f.setPointSizeF(10.0)
    f.setHintingPreference(QFont.PreferNoHinting)
    return f


def apply(app: QApplication, theme_setting: str) -> Palette:
    global _current
    p = resolve(theme_setting)
    _current = p
    app.setFont(base_font())
    pal = QPalette()
    pal.setColor(QPalette.Window, QColor(p.bg))
    pal.setColor(QPalette.WindowText, QColor(p.text))
    pal.setColor(QPalette.Base, QColor(p.surface))
    pal.setColor(QPalette.AlternateBase, QColor(p.surface2))
    pal.setColor(QPalette.Text, QColor(p.text))
    pal.setColor(QPalette.Button, QColor(p.surface2))
    pal.setColor(QPalette.ButtonText, QColor(p.text))
    pal.setColor(QPalette.Highlight, QColor(p.accent))
    pal.setColor(QPalette.HighlightedText, QColor(p.accent_text))
    pal.setColor(QPalette.ToolTipBase, QColor(p.surface))
    pal.setColor(QPalette.ToolTipText, QColor(p.text))
    pal.setColor(QPalette.PlaceholderText, QColor(p.text3))
    pal.setColor(QPalette.Link, QColor(p.accent))
    pal.setColor(QPalette.Disabled, QPalette.Text, QColor(p.text3))
    pal.setColor(QPalette.Disabled, QPalette.ButtonText, QColor(p.text3))
    pal.setColor(QPalette.Disabled, QPalette.WindowText, QColor(p.text3))
    app.setPalette(pal)
    app.setStyleSheet(stylesheet(p, _chevron_file(p.text2)))
    return p


def _chevron_file(color: str) -> str:
    """Write the combo-box arrow as a small SVG file (stylesheets reference images by path)."""
    try:
        from .. import paths

        folder = paths.data_dir() / "ui-cache"
        folder.mkdir(parents=True, exist_ok=True)
        f = folder / f"chevron-{color.lstrip('#')}.svg"
        if not f.exists():
            f.write_text(
                f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="{color}" '
                f'stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="m6 9 6 6 6-6"/></svg>',
                encoding="utf-8",
            )
        return f.as_posix()
    except OSError:
        return ""


def stylesheet(p: Palette, chevron: str = "") -> str:
    arrow = f'QComboBox::down-arrow {{ image: url("{chevron}"); width: 12px; height: 12px; }}' if chevron else ""
    return arrow + f"""
* {{ outline: none; }}
QWidget {{ color: {p.text}; }}
QMainWindow, QDialog {{ background: {p.bg}; }}
QToolTip {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong}; border-radius: 6px; padding: 6px 8px; }}

#NavRail {{ background: {p.nav}; border: none; }}
#NavRail QLabel#BrandName {{ font-size: 15pt; font-weight: 700; color: {p.text}; }}
#NavRail QLabel#BrandTag {{ font-size: 8.5pt; font-weight: 700; color: {p.accent}; letter-spacing: 1px; }}
QPushButton#NavButton {{
    text-align: left; padding: 9px 12px; border: none; border-radius: 8px; background: transparent;
    color: {p.text2}; font-size: 10.5pt; font-weight: 500; min-height: 22px;
}}
QPushButton#NavButton:hover {{ background: {p.hover}; color: {p.text}; }}
QPushButton#NavButton:checked {{ background: {p.accent_soft}; color: {p.accent}; font-weight: 700; }}
QPushButton#NavButton:focus {{ border: 1px solid {p.accent}; }}
#NavFooter QLabel {{ color: {p.text3}; font-size: 8.5pt; }}

#PageTitle {{ font-size: 21pt; font-weight: 700; color: {p.text}; }}
#PageSubtitle {{ font-size: 10.5pt; color: {p.text2}; }}
#SectionTitle {{ font-size: 12.5pt; font-weight: 700; color: {p.text}; }}
#Muted {{ color: {p.text2}; }}
#Faint {{ color: {p.text3}; font-size: 9pt; }}
#Hint {{ color: {p.text3}; font-size: 9.5pt; }}
#Strong {{ font-weight: 700; }}
#ValueBig {{ font-size: 15pt; font-weight: 700; }}

QFrame#Card, QFrame#ResultCard, QFrame#AlertCard {{
    background: {p.surface}; border: 1px solid {p.border}; border-radius: 10px;
}}
QFrame#ResultCard:hover, QFrame#AlertCard:hover {{ border-color: {p.border_strong}; }}
QFrame#HeroCard {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 14px; }}
QFrame#Divider {{ background: {p.border}; max-height: 1px; min-height: 1px; border: none; }}
QFrame#DropZone {{ background: {p.surface2}; border: 2px dashed {p.border_strong}; border-radius: 12px; }}
QFrame#DropZone[active="true"] {{ border-color: {p.accent}; background: {p.accent_soft}; }}
QFrame#ValueBox {{ background: {p.surface2}; border: 1px solid {p.border}; border-radius: 8px; }}
QFrame#StatTile {{ background: {p.surface}; border: 1px solid {p.border}; border-radius: 10px; }}
QLabel#StatValue {{ font-size: 22pt; font-weight: 700; color: {p.text}; }}
QLabel#StatLabel {{ color: {p.text2}; font-size: 9.5pt; }}

QLabel#Pill {{ border-radius: 9px; padding: 2px 9px; font-size: 8.5pt; font-weight: 700; }}
QLabel#Pill[tone="high"] {{ background: {p.danger_soft}; color: {p.danger}; }}
QLabel#Pill[tone="medium"] {{ background: {p.amber_soft}; color: {p.amber}; }}
QLabel#Pill[tone="low"] {{ background: {p.info_soft}; color: {p.info}; }}
QLabel#Pill[tone="ok"] {{ background: {p.success_soft}; color: {p.success}; }}
QLabel#Pill[tone="neutral"] {{ background: {p.hover}; color: {p.text2}; }}
QLabel#Pill[tone="accent"] {{ background: {p.accent_soft}; color: {p.accent}; }}
QLabel#TypeBadge {{ border-radius: 5px; padding: 2px 6px; font-size: 8pt; font-weight: 800; color: #FFFFFF; }}

QPushButton {{
    background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong}; border-radius: 6px;
    padding: 6px 14px; min-height: 22px; font-weight: 600;
}}
QPushButton:hover {{ background: {p.hover}; }}
QPushButton:pressed {{ background: {p.border}; }}
QPushButton:focus {{ border: 2px solid {p.accent}; padding: 5px 13px; }}
QPushButton:disabled {{ color: {p.text3}; background: {p.surface2}; border-color: {p.border}; }}
QPushButton#Primary {{ background: {p.accent}; color: {p.accent_text}; border: 1px solid {p.accent}; }}
QPushButton#Primary:hover {{ background: {p.accent_hover}; border-color: {p.accent_hover}; }}
QPushButton#Primary:focus {{ border: 2px solid {p.text}; }}
QPushButton#Primary:disabled {{ background: {p.border}; color: {p.text3}; border-color: {p.border}; }}
QPushButton#Subtle {{ background: transparent; border: 1px solid transparent; color: {p.text2}; padding: 5px 9px; font-weight: 600; }}
QPushButton#Subtle:hover {{ background: {p.hover}; color: {p.text}; }}
QPushButton#Subtle:focus {{ border: 2px solid {p.accent}; padding: 4px 8px; }}
QPushButton#Danger {{ color: {p.danger}; }}
QPushButton#Link {{ background: transparent; border: none; color: {p.accent}; padding: 2px 0; font-weight: 600; text-align: left; }}
QPushButton#Link:hover {{ text-decoration: underline; }}
QPushButton#Link:focus {{ border: none; text-decoration: underline; }}
QToolButton {{ background: transparent; border: 1px solid transparent; border-radius: 6px; padding: 5px; }}
QToolButton:hover {{ background: {p.hover}; }}
QToolButton:focus {{ border: 2px solid {p.accent}; }}

QLineEdit, QPlainTextEdit, QTextEdit, QSpinBox, QDoubleSpinBox {{
    background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong}; border-radius: 6px;
    padding: 6px 10px; selection-background-color: {p.selection}; selection-color: {p.text};
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{ border: 2px solid {p.accent}; padding: 5px 9px; }}
QSpinBox::up-button, QSpinBox::down-button, QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{ width: 0px; border: none; }}
QLineEdit#BigSearch {{ font-size: 12.5pt; padding: 10px 14px; border-radius: 8px; }}
QLineEdit#BigSearch:focus {{ padding: 9px 13px; }}
QComboBox {{
    background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong}; border-radius: 6px; padding: 6px 10px; min-height: 22px;
}}
QComboBox:focus {{ border: 2px solid {p.accent}; padding: 5px 9px; }}
QComboBox::drop-down {{ border: none; width: 26px; subcontrol-origin: padding; subcontrol-position: center right; }}
QComboBox QAbstractItemView {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong};
    selection-background-color: {p.accent_soft}; selection-color: {p.text}; padding: 4px; outline: none; }}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{ width: 18px; height: 18px; border-radius: 4px; border: 1px solid {p.border_strong}; background: {p.surface}; }}
QCheckBox::indicator:checked {{ background: {p.accent}; border-color: {p.accent}; image: none; }}
QCheckBox:focus {{ color: {p.accent}; }}
QSlider::groove:horizontal {{ height: 4px; background: {p.border}; border-radius: 2px; }}
QSlider::handle:horizontal {{ width: 16px; height: 16px; margin: -6px 0; border-radius: 8px; background: {p.accent}; }}
QSlider::sub-page:horizontal {{ background: {p.accent}; border-radius: 2px; }}

QTabBar::tab {{ background: transparent; color: {p.text2}; padding: 8px 14px; border: none; border-bottom: 2px solid transparent; font-weight: 600; }}
QTabBar::tab:selected {{ color: {p.text}; border-bottom: 2px solid {p.accent}; }}
QTabBar::tab:hover {{ color: {p.text}; }}
QTabWidget::pane {{ border: none; }}

QTableView, QTreeView, QListView {{
    background: {p.surface}; alternate-background-color: {p.surface2}; border: 1px solid {p.border}; border-radius: 10px;
    gridline-color: transparent; selection-background-color: {p.selection}; selection-color: {p.text};
}}
QTableView::item {{ padding: 4px 8px; border: none; }}
QTableView:focus, QListView:focus {{ border: 1px solid {p.accent}; }}
QHeaderView {{ background: transparent; }}
QHeaderView::section {{ background: {p.surface2}; color: {p.text2}; border: none; border-bottom: 1px solid {p.border};
    padding: 7px 8px; font-weight: 700; font-size: 9pt; }}
QTableCornerButton::section {{ background: {p.surface2}; border: none; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 11px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: {p.scroll}; border-radius: 3px; min-height: 30px; margin: 0 2px; }}
QScrollBar::handle:vertical:hover {{ background: {p.text3}; margin: 0; border-radius: 4px; }}
QScrollBar:horizontal {{ background: transparent; height: 11px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: {p.scroll}; border-radius: 3px; min-width: 30px; margin: 2px 0; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}

QProgressBar {{ background: {p.border}; border: none; border-radius: 2px; max-height: 4px; min-height: 4px; text-align: center; }}
QProgressBar::chunk {{ background: {p.accent}; border-radius: 2px; }}

QMenu {{ background: {p.surface}; color: {p.text}; border: 1px solid {p.border_strong}; border-radius: 8px; padding: 4px; }}
QMenu::item {{ padding: 7px 26px 7px 12px; border-radius: 5px; }}
QMenu::item:selected {{ background: {p.hover}; }}
QMenu::separator {{ height: 1px; background: {p.border}; margin: 4px 6px; }}

#StatusBar {{ background: {p.surface}; border-top: 1px solid {p.border}; }}
#StatusBar QLabel {{ color: {p.text2}; font-size: 9pt; }}

QFrame#InfoBar {{ border-radius: 8px; border: 1px solid {p.border_strong}; background: {p.surface}; }}
QFrame#InfoBar[tone="success"] {{ background: {p.success_soft}; border-color: {p.success}; }}
QFrame#InfoBar[tone="warning"] {{ background: {p.amber_soft}; border-color: {p.amber}; }}
QFrame#InfoBar[tone="error"] {{ background: {p.danger_soft}; border-color: {p.danger}; }}
QFrame#InfoBar[tone="info"] {{ background: {p.info_soft}; border-color: {p.info}; }}
QFrame#InfoBar QLabel {{ background: transparent; }}
QGraphicsView {{ border: 1px solid {p.border}; border-radius: 10px; background: {p.graph_bg}; }}
QSplitter::handle {{ background: transparent; }}
"""


def type_color(ext: str) -> str:
    return {
        ".pdf": "#C2410C",
        ".docx": "#1D5FB5",
        ".xlsx": "#15803D",
        ".pptx": "#B4451F",
        ".md": "#5B5BD6",
        ".markdown": "#5B5BD6",
        ".txt": "#5F6B7A",
        ".csv": "#0E7C86",
    }.get(ext.lower(), "#5F6B7A")
