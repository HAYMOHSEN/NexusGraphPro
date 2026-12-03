"""Main window: navigation rail, pages, status bar, notifications, drag & drop, shortcuts."""
from __future__ import annotations

import logging
import os
from typing import List

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QButtonGroup,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import APP_NAME
from ..core.parser import SUPPORTED_EXTENSIONS, is_supported
from ..i18n import tr
from . import brand, icons, theme
from .widgets import Toaster, button, label

logger = logging.getLogger(__name__)

NAV = [
    ("home", "nav.home"),
    ("search", "nav.search"),
    ("radar", "nav.radar"),
    ("metrics", "nav.metrics"),
    ("graph", "nav.graph"),
    ("library", "nav.library"),
]
PAGE_SETTINGS = 6
PAGE_ABOUT = 7


class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.c = controller
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(brand.app_icon())
        self.setMinimumSize(980, 640)
        self.resize(1320, 840)
        self.setAcceptDrops(True)
        self._build()
        self._shortcuts()
        self.c.busy_changed.connect(self._on_busy)
        self.c.progress.connect(self._on_progress)
        self.c.library_changed.connect(self._on_library_changed)
        self.c.sources_changed.connect(self._update_status)
        self.c.radar_started.connect(lambda _n: self.goto(2))
        self._update_status()

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        from .pages.about import AboutPage
        from .pages.graph import GraphPage
        from .pages.home import HomePage
        from .pages.library import LibraryPage
        from .pages.metrics import MetricsPage
        from .pages.radar import RadarPage
        from .pages.search import SearchPage
        from .pages.settings import SettingsPage

        pal = theme.current()
        root = QWidget()
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # navigation rail
        rail = QFrame()
        self.rail = rail
        rail.setObjectName("NavRail")
        rail.setFixedWidth(236)
        rl = QVBoxLayout(rail)
        rl.setContentsMargins(14, 18, 14, 14)
        rl.setSpacing(4)
        brand_row = QHBoxLayout()
        brand_row.setSpacing(10)
        logo = QLabel()
        logo.setPixmap(brand.logo_pixmap(34, dpr=2.0))
        logo.setFixedSize(34, 34)
        brand_row.addWidget(logo)
        names = QVBoxLayout()
        names.setSpacing(0)
        bn = label("NexusGraph", "BrandName")
        bt = label("PRO", "BrandTag")
        self.brand_labels = (bn, bt)
        names.addWidget(bn)
        names.addWidget(bt)
        brand_row.addLayout(names, 1)
        rl.addLayout(brand_row)
        rl.addSpacing(18)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)
        self.nav_buttons: List[QPushButton] = []

        def nav_button(icon_name: str, text_key: str, index: int, shortcut: str = "") -> QPushButton:
            b = QPushButton(tr(text_key).replace("&", "&&"))
            b.setObjectName("NavButton")
            b.setFocusPolicy(Qt.TabFocus)
            b.setCheckable(True)
            b.setIcon(icons.icon(icon_name, color=pal.text2, active_color=pal.accent))
            b.setIconSize(QSize(20, 20))
            b.setCursor(Qt.PointingHandCursor)
            b.setAccessibleName(tr(text_key))
            if shortcut:
                b.setToolTip(f"{tr(text_key)} ({shortcut})")
            b.clicked.connect(lambda _=False, i=index: self.goto(i))
            self.nav_group.addButton(b, index)
            self.nav_buttons.append(b)
            return b

        for i, (ic, key) in enumerate(NAV):
            rl.addWidget(nav_button(ic, key, i, f"Ctrl+{i + 1}"))
        rl.addStretch(1)
        rl.addWidget(nav_button("settings", "nav.settings", PAGE_SETTINGS, "Ctrl+,"))
        rl.addWidget(nav_button("help", "nav.about", PAGE_ABOUT, "F1"))
        foot = QFrame()
        self.rail_footer = foot
        foot.setObjectName("NavFooter")
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(6, 10, 6, 0)
        fl.setSpacing(6)
        shield = QLabel()
        shield.setPixmap(icons.pixmap("shield", pal.success, 14))
        fl.addWidget(shield, 0, Qt.AlignTop)
        off = label(tr("nav.offline"), wrap=True)
        fl.addWidget(off, 1)
        rl.addWidget(foot)
        outer.addWidget(rail)

        # content + status bar
        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(0, 0, 0, 0)
        rv.setSpacing(0)
        self.content_host = QWidget()
        self.content_host.setFocusPolicy(Qt.ClickFocus)
        ch = QVBoxLayout(self.content_host)
        ch.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        ch.addWidget(self.stack)
        rv.addWidget(self.content_host, 1)

        self.pages = [
            HomePage(self),
            SearchPage(self),
            RadarPage(self),
            MetricsPage(self),
            GraphPage(self),
            LibraryPage(self),
            SettingsPage(self),
            AboutPage(self),
        ]
        for p in self.pages:
            self.stack.addWidget(p)
        self.stack.currentChanged.connect(self._on_page_changed)

        sb = QFrame()
        sb.setObjectName("StatusBar")
        sb.setFixedHeight(34)
        sl = QHBoxLayout(sb)
        sl.setContentsMargins(16, 0, 10, 0)
        sl.setSpacing(10)
        self.status_icon = QLabel()
        self.status_icon.setPixmap(icons.pixmap("check_circle", pal.success, 14))
        sl.addWidget(self.status_icon)
        self.status_label = label("")
        sl.addWidget(self.status_label, 1)
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(220)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        sl.addWidget(self.progress_bar)
        self.cancel_btn = button(tr("progress.cancel"), "stop", "Subtle", on_click=self.c.cancel_indexing)
        self.cancel_btn.hide()
        sl.addWidget(self.cancel_btn)
        rv.addWidget(sb)
        outer.addWidget(right, 1)

        self.toaster = Toaster(self.content_host)
        self._status_override = ""
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(self._clear_status_override)

    def _shortcuts(self) -> None:
        for i in range(6):
            QShortcut(QKeySequence(f"Ctrl+{i + 1}"), self, activated=lambda i=i: self.goto(i))
        QShortcut(QKeySequence("Ctrl+F"), self, activated=self.focus_search)
        QShortcut(QKeySequence("Ctrl+O"), self, activated=self.choose_folder)
        QShortcut(QKeySequence("Ctrl+Shift+O"), self, activated=self.choose_files)
        QShortcut(QKeySequence("Ctrl+R"), self, activated=self.choose_draft)
        QShortcut(QKeySequence("F5"), self, activated=self.c.rescan_all)
        QShortcut(QKeySequence("Ctrl+,"), self, activated=lambda: self.goto(PAGE_SETTINGS))
        QShortcut(QKeySequence("F1"), self, activated=lambda: self.goto(PAGE_ABOUT))

    # ------------------------------------------------------------------ navigation
    def goto(self, index: int) -> None:
        index = max(0, min(index, len(self.pages) - 1))
        if index == self.stack.currentIndex():
            self._on_page_changed(index)
        self.stack.setCurrentIndex(index)
        btn = self.nav_group.button(index)
        if btn is not None:
            btn.setChecked(True)

    def current_page(self) -> int:
        return self.stack.currentIndex()

    def _on_page_changed(self, index: int) -> None:
        page = self.pages[index]
        if hasattr(page, "on_shown"):
            page.on_shown()

    def focus_search(self) -> None:
        self.goto(1)
        self.pages[1].focus_input()

    def show_and_raise(self) -> None:
        if self.isMinimized():
            self.showNormal()
        self.show()
        self.raise_()
        self.activateWindow()
        self.content_host.setFocus(Qt.OtherFocusReason)

    # ------------------------------------------------------------------ dialogs
    def _file_filter(self) -> str:
        pats = " ".join(f"*{e}" for e in SUPPORTED_EXTENSIONS)
        return f"{tr('filedialog.drafts')} ({pats})"

    def choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, tr("filedialog.choose_folder"))
        if folder:
            self.c.add_folder(folder)

    def choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, tr("filedialog.choose_files"), "", self._file_filter())
        if files:
            self.c.add_files(files)

    def choose_draft(self) -> None:
        start = self.c.settings.last_draft_dir if os.path.isdir(self.c.settings.last_draft_dir or "") else ""
        path, _ = QFileDialog.getOpenFileName(self, tr("filedialog.choose_draft"), start, self._file_filter())
        if path:
            self.goto(2)
            self.c.check_draft(path)

    def confirm(self, title: str, text: str, ok_text: str) -> bool:
        box = QMessageBox(self)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle(title)
        box.setText(text)
        ok = box.addButton(ok_text, QMessageBox.AcceptRole)
        box.addButton(tr("dialog.cancel"), QMessageBox.RejectRole)
        box.setDefaultButton(ok)
        box.exec()
        return box.clickedButton() is ok

    # ------------------------------------------------------------------ notifications & status
    def toast(self, text: str, tone: str = "info", action_text: str = "", action=None, timeout_ms: int = 5000) -> None:
        self.toaster.show(text, tone, action_text, action, timeout_ms)

    def resizeEvent(self, e):  # noqa: N802
        super().resizeEvent(e)
        compact = self.width() < 1180
        self.rail.setFixedWidth(84 if compact else 236)
        for item in (*self.brand_labels, self.rail_footer):
            item.setVisible(not compact)
        for nav in self.nav_buttons:
            nav.setText("" if compact else nav.accessibleName().replace("&", "&&"))
        self.toaster.relayout()

    def set_status_message(self, text: str, ms: int = 8000) -> None:
        self._status_override = text
        self.status_label.setText(text)
        self._status_timer.start(ms)

    def _clear_status_override(self) -> None:
        self._status_override = ""
        self._update_status()

    def _update_status(self) -> None:
        if self.c.indexer.busy or self._status_override:
            return
        try:
            stats = self.c.db.stats()
        except Exception:
            stats = {"indexed": 0}
        parts = [tr("status.ready", docs=f"{stats.get('indexed', 0):,}")]
        if self.c.watch_paused:
            parts.append(tr("status.paused"))
        elif self.c.watcher.watched_folders:
            parts.append(tr("status.watching", n=len(self.c.watcher.watched_folders)))
        self.status_label.setText(" · ".join(parts))

    def _on_busy(self, busy: bool) -> None:
        pal = theme.current()
        self.progress_bar.setVisible(busy)
        self.cancel_btn.setVisible(busy)
        self.status_icon.setPixmap(icons.pixmap("refresh" if busy else "check_circle", pal.accent if busy else pal.success, 14))
        if busy:
            self.progress_bar.setRange(0, 0)
            self.status_label.setText(tr("progress.scanning"))
        else:
            self._update_status()

    def _on_progress(self, done: int, total: int, name: str) -> None:
        if total <= 0:
            self.progress_bar.setRange(0, 0)
            self.status_label.setText(tr("progress.scanning"))
            return
        self.progress_bar.setRange(0, total)
        self.progress_bar.setValue(done)
        if name:
            self.status_label.setText(tr("progress.indexing", done=f"{min(done + 1, total):,}", total=f"{total:,}", name=name))

    def _on_library_changed(self) -> None:
        self._update_status()
        for i, p in enumerate(self.pages):
            if hasattr(p, "mark_dirty"):
                p.mark_dirty(visible=(i == self.stack.currentIndex()))

    # ------------------------------------------------------------------ drag & drop
    def dragEnterEvent(self, e):  # noqa: N802
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            radar = self.pages[2]
            if self.stack.currentIndex() == 2 and hasattr(radar, "set_drop_active"):
                radar.set_drop_active(True)

    def dragLeaveEvent(self, e):  # noqa: N802
        if hasattr(self.pages[2], "set_drop_active"):
            self.pages[2].set_drop_active(False)

    def dropEvent(self, e):  # noqa: N802
        if hasattr(self.pages[2], "set_drop_active"):
            self.pages[2].set_drop_active(False)
        local = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        if not local:
            return
        folders = [p for p in local if os.path.isdir(p)]
        files = [p for p in local if os.path.isfile(p)]
        if self.stack.currentIndex() == 2 and files:
            f = files[0]
            if is_supported(f):
                self.c.check_draft(f)
            else:
                self.toast(tr("toast.unsupported"), "warning")
            return
        for d in folders:
            self.c.add_folder(d)
        if files:
            self.c.add_files(files)
        e.acceptProposedAction()

    def closeEvent(self, e):  # noqa: N802
        self.c.on_window_close(e)
