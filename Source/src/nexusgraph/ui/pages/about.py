"""Help & About page: privacy, how it works, shortcuts, support, diagnostics, licences."""
from __future__ import annotations

import platform
import sys

from PySide6.QtCore import QUrl, Qt, qVersion
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel

from ... import APP_NAME, PUBLISHER, SUPPORT_EMAIL, __version__, paths
from ...i18n import language, tr
from .. import brand
from ..widgets import Card, Pill, button, label, show_in_folder
from . import Page

LICENSES = [
    ("Qt 6 / PySide6", "LGPL-3.0"),
    ("Python", "PSF License"),
    ("NumPy", "BSD-3-Clause"),
    ("pypdf", "BSD-3-Clause"),
    ("pypdfium2 / PDFium", "Apache-2.0 / BSD-3-Clause"),
    ("python-docx", "MIT"),
    ("openpyxl", "MIT"),
    ("python-pptx", "MIT"),
    ("lxml", "BSD-3-Clause"),
    ("Pillow", "MIT-CMU (HPND)"),
    ("XlsxWriter", "BSD-2-Clause"),
    ("watchdog", "Apache-2.0"),
    ("defusedxml", "PSF License"),
    ("et-xmlfile", "MIT"),
    ("typing-extensions", "PSF License"),
]


class AboutPage(Page):
    def __init__(self, win):
        super().__init__(win, tr("about.title"), tr("about.subtitle", v=__version__))
        ident = Card(margins=22)
        row = QHBoxLayout()
        row.setSpacing(18)
        logo = QLabel()
        logo.setPixmap(brand.logo_pixmap(72, dpr=2.0))
        logo.setFixedSize(72, 72)
        row.addWidget(logo)
        names = QGridLayout()
        names.addWidget(label(APP_NAME, "PageTitle"), 0, 0)
        names.addWidget(label(tr("app.tagline"), "Muted"), 1, 0)
        names.addWidget(label(f"{tr('about.subtitle', v=__version__)}", "Faint"), 2, 0)
        row.addLayout(names, 1)
        btns = QHBoxLayout()
        btns.setSpacing(8)
        policy = QUrl.fromLocalFile(str(paths.resource_dir() / "privacy-policy.html"))
        if language() == "ar":
            policy.setFragment("ar")
        btns.addWidget(button(tr("about.privacy_policy"), "shield", on_click=lambda: QDesktopServices.openUrl(policy)))
        btns.addWidget(button(tr("about.support"), "mail", on_click=self._mail))
        row.addLayout(btns)
        ident.body.addLayout(row)
        self.body.addWidget(ident)

        cols = QHBoxLayout()
        cols.setSpacing(16)
        privacy = Card(tr("about.privacy.title"))
        privacy.body.addWidget(label(tr("about.privacy.body"), "Muted", wrap=True))
        privacy.body.addStretch(1)
        cols.addWidget(privacy, 1)
        how = Card(tr("about.how.title"))
        how.body.addWidget(label(tr("about.how.body"), "Muted", wrap=True, rich=True))
        cols.addWidget(how, 1)
        self.body.addLayout(cols)

        keys = Card(tr("about.shortcuts"))
        grid = QGridLayout()
        grid.setHorizontalSpacing(18)
        grid.setVerticalSpacing(8)
        shortcuts = [
            ("Ctrl+F", "shortcut.search"), ("Ctrl+O", "shortcut.add"), ("Ctrl+Shift+O", "shortcut.add_files"),
            ("Ctrl+R", "shortcut.check"), ("F5", "shortcut.rescan"), ("Ctrl+1 … Ctrl+6", "shortcut.pages"),
            ("Ctrl+,", "shortcut.settings"), ("F1", "shortcut.help"),
        ]
        for i, (k, desc) in enumerate(shortcuts):
            r, c = divmod(i, 2)
            p = Pill(k, "neutral")
            p.setAlignment(Qt.AlignCenter)
            grid.addWidget(p, r, c * 2)
            grid.addWidget(label(tr(desc)), r, c * 2 + 1)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        keys.body.addLayout(grid)
        self.body.addWidget(keys)

        diag = Card(tr("about.licenses"))
        lic = QGridLayout()
        lic.setHorizontalSpacing(18)
        lic.setVerticalSpacing(4)
        for i, (name, kind) in enumerate(LICENSES):
            r, c = divmod(i, 3)
            lic.addWidget(label(f"{name} — {kind}", "Muted"), r, c)
        diag.body.addLayout(lic)
        diag.body.addWidget(label("Qt is used under the LGPL-3.0 as a dynamically linked library; its source is available "
                                  "from qt.io. " if language() == "en" else
                                  "تُستخدم مكتبة Qt بموجب ترخيص LGPL-3.0 كمكتبة مرتبطة ديناميكياً، ومصدرها متاح على qt.io.",
                                  "Faint", wrap=True))
        drow = QHBoxLayout()
        drow.addWidget(button(tr("about.copy_diag"), "copy", on_click=self._copy_diag))
        drow.addWidget(button(tr("about.logs"), "folder", "Subtle", on_click=self._logs))
        drow.addStretch(1)
        drow.addWidget(label(f"© 2026 {PUBLISHER}", "Faint"))
        diag.body.addLayout(drow)
        self.body.addWidget(diag)
        self.body.addStretch(1)

    def _mail(self) -> None:
        QDesktopServices.openUrl(QUrl(f"mailto:{SUPPORT_EMAIL}?subject={APP_NAME}%20{__version__}"))

    def _logs(self) -> None:
        err = show_in_folder(str(paths.physical_data_dir() / "logs"))
        if err:
            self.win.toast(err, "error")

    def _copy_diag(self) -> None:
        stats = self.c.db.stats()
        s = self.c.settings
        lines = [
            f"{APP_NAME} {__version__}",
            f"OS: {platform.platform()} ({platform.machine()})",
            f"Python {sys.version.split()[0]} · Qt {qVersion()}",
            f"Packaged (MSIX): {'yes' if paths.is_packaged() else 'no'}",
            f"Language: {s.language} · Theme: {s.theme}",
            f"Sources: {len(s.folders)} folders, {len(s.files)} files, {len(s.excluded)} excluded",
            f"Documents: {stats['documents']} ({stats['problems']} with problems) · Passages: {stats['passages']} · Facts: {stats['facts']}",
            f"Watching: {len(self.c.watcher.watched_folders)} · Watch failures: {len(self.c.watcher.failed_folders)}",
            f"Tolerance: {s.tolerance_pct}% · Max file: {s.max_file_mb} MB",
        ]
        QGuiApplication.clipboard().setText("\n".join(lines))
        self.win.toast(tr("about.diag_copied"), "success")
