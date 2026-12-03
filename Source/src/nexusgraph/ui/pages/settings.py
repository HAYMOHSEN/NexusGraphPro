"""Settings page (changes apply and save immediately)."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QComboBox, QDoubleSpinBox, QHBoxLayout, QSpinBox, QVBoxLayout, QWidget

from ... import paths
from ...i18n import tr
from ..widgets import Card, Divider, ToggleSwitch, button, label, show_in_folder
from . import Page


class SettingsPage(Page):
    def __init__(self, win):
        super().__init__(win, tr("settings.title"), tr("settings.subtitle"))
        s = self.c.settings

        # appearance ---------------------------------------------------------
        appearance = Card(tr("settings.appearance"))
        self.theme = QComboBox()
        for key, val in (("settings.theme.system", "system"), ("settings.theme.light", "light"), ("settings.theme.dark", "dark")):
            self.theme.addItem(tr(key), val)
        self.theme.setCurrentIndex(max(0, self.theme.findData(s.theme)))
        self.theme.currentIndexChanged.connect(lambda _i: self.c.update_setting("theme", self.theme.currentData()))
        self._row(appearance, tr("settings.theme"), "", self.theme)
        self.lang = QComboBox()
        self.lang.addItem(tr("settings.lang.auto"), "auto")
        self.lang.addItem("English", "en")
        self.lang.addItem("العربية", "ar")
        self.lang.setCurrentIndex(max(0, self.lang.findData(s.language)))
        self.lang.currentIndexChanged.connect(lambda _i: self.c.update_setting("language", self.lang.currentData()))
        self._row(appearance, tr("settings.language"), "", self.lang)
        self.body.addWidget(appearance)

        # library ------------------------------------------------------------
        lib = Card(tr("settings.library"))
        self.watch = self._check(s.auto_watch, "auto_watch")
        self._row(lib, tr("settings.auto_watch"), tr("settings.auto_watch.hint"), self.watch)
        self.hidden = self._check(s.skip_hidden, "skip_hidden")
        self._row(lib, tr("settings.skip_hidden"), "", self.hidden)
        self.maxsize = QSpinBox()
        self.maxsize.setRange(1, 2048)
        self.maxsize.setValue(s.max_file_mb)
        self.maxsize.setSuffix(tr("settings.mb"))
        self.maxsize.setButtonSymbols(QSpinBox.NoButtons)
        self.maxsize.setAccessibleName(tr("settings.max_size"))
        self.maxsize.editingFinished.connect(lambda: self.c.update_setting("max_file_mb", self.maxsize.value()))
        self._row(lib, tr("settings.max_size"), "", self.maxsize)
        self.body.addWidget(lib)

        # radar --------------------------------------------------------------
        rad = Card(tr("settings.radar"))
        self.tol = QDoubleSpinBox()
        self.tol.setRange(0.0, 50.0)
        self.tol.setDecimals(1)
        self.tol.setSingleStep(0.5)
        self.tol.setSuffix(" %")
        self.tol.setValue(s.tolerance_pct)
        self.tol.setButtonSymbols(QSpinBox.NoButtons)
        self.tol.setAccessibleName(tr("settings.tolerance"))
        self.tol.editingFinished.connect(lambda: self.c.update_setting("tolerance_pct", round(self.tol.value(), 1)))
        self._row(rad, tr("settings.tolerance"), tr("settings.tolerance.hint"), self.tol)
        self.live = self._check(s.live_alerts, "live_alerts")
        self._row(rad, tr("settings.live"), tr("settings.live.hint"), self.live)
        self.restore_btn = button(tr("settings.restore_dismissed"), "eye_off", on_click=self._restore)
        self._row(rad, tr("settings.restore_dismissed"), "", self.restore_btn)
        self.body.addWidget(rad)

        # graph & behaviour ---------------------------------------------------
        g = Card(tr("settings.graph"))
        self.maxc = QSpinBox()
        self.maxc.setRange(10, 150)
        self.maxc.setSingleStep(5)
        self.maxc.setValue(s.graph_max_concepts)
        self.maxc.setButtonSymbols(QSpinBox.NoButtons)
        self.maxc.setAccessibleName(tr("settings.max_concepts"))
        self.maxc.editingFinished.connect(lambda: self.c.update_setting("graph_max_concepts", self.maxc.value()))
        self._row(g, tr("settings.max_concepts"), "", self.maxc)
        self.body.addWidget(g)

        beh = Card(tr("settings.behavior"))
        self.tray = self._check(s.close_to_tray, "close_to_tray")
        self._row(beh, tr("settings.close_to_tray"), "", self.tray)
        self.body.addWidget(beh)

        # data ---------------------------------------------------------------
        data = Card(tr("settings.data"))
        data.body.addWidget(label(tr("settings.data.body"), "Muted", wrap=True))
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addWidget(button(tr("settings.open_data"), "folder", on_click=self._open_data))
        row.addWidget(button(tr("settings.rebuild"), "refresh", on_click=self._rebuild))
        row.addWidget(button(tr("settings.clear"), "trash", "Danger", on_click=self._clear))
        row.addWidget(button(tr("settings.reset"), "settings", on_click=self._reset))
        row.addStretch(1)
        data.body.addLayout(row)
        self.body.addWidget(data)
        self.body.addStretch(1)

    def _check(self, value: bool, name: str) -> QCheckBox:
        cb = ToggleSwitch()
        cb.setChecked(value)
        cb.toggled.connect(lambda v: self.c.update_setting(name, bool(v)))
        return cb

    def _row(self, card: Card, title: str, hint: str, control: QWidget) -> None:
        if card.body.count() > 1:
            card.body.addWidget(Divider())
        row = QHBoxLayout()
        row.setSpacing(16)
        col = QVBoxLayout()
        col.setSpacing(2)
        t = label(title, "Strong", wrap=True)
        col.addWidget(t)
        if hint:
            col.addWidget(label(hint, "Muted", wrap=True))
        row.addLayout(col, 1)
        control.setMinimumWidth(180 if not isinstance(control, QCheckBox) else 0)
        if isinstance(control, QCheckBox):
            control.setAccessibleName(title)
        row.addWidget(control, 0, Qt.AlignVCenter)
        card.body.addLayout(row)

    def populate(self) -> None:
        n = len(self.c.db.dismissed_keys())
        self.restore_btn.setText(f"{tr('settings.restore_dismissed')} ({n})")
        self.restore_btn.setEnabled(n > 0)

    def _restore(self) -> None:
        n = self.c.db.clear_dismissed()
        self.win.toast(tr("settings.restored", n=n), "success")
        self.populate()

    def _open_data(self) -> None:
        err = show_in_folder(str(paths.physical_data_dir()))
        if err:
            self.win.toast(err, "error")

    def _rebuild(self) -> None:
        if self.win.confirm(tr("settings.rebuild"), tr("settings.rebuild_confirm"), tr("dialog.rebuild")):
            self.c.rebuild_index()

    def _clear(self) -> None:
        if self.win.confirm(tr("settings.clear"), tr("settings.clear_confirm"), tr("dialog.clear")):
            self.c.clear_library()

    def _reset(self) -> None:
        if self.win.confirm(tr("settings.reset"), tr("settings.reset_confirm"), tr("dialog.reset")):
            self.c.reset_settings()
            self.win.toast(tr("toast.reset"), "success")
