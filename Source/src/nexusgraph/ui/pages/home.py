"""Overview page: onboarding for new users, dashboard afterwards."""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QLabel, QLineEdit, QVBoxLayout

from ...core import radar
from ...i18n import tr
from .. import brand, icons, theme
from ..widgets import Card, Pill, StatTile, TypeBadge, bidi, button, clear_layout, label
from ..workers import run_in_background
from . import Page, alive


class HomePage(Page):
    def __init__(self, win):
        super().__init__(win, tr("home.title"), tr("home.subtitle"))
        self.container = QVBoxLayout()
        self.container.setSpacing(16)
        self.body.addLayout(self.container)
        self.body.addStretch(1)
        self._inconsistent = None

    # ------------------------------------------------------------------ onboarding
    def _hero(self) -> None:
        pal = theme.current()
        self.header.hide()
        hero = Card(name="HeroCard", margins=34, spacing=14)
        row = QHBoxLayout()
        row.setSpacing(28)
        logo = QLabel()
        logo.setPixmap(brand.logo_pixmap(112, dpr=2.0))
        logo.setFixedSize(112, 112)
        row.addWidget(logo, 0, Qt.AlignTop)
        col = QVBoxLayout()
        col.setSpacing(12)
        t = label(tr("home.hero.title"), "PageTitle", wrap=True)
        col.addWidget(t)
        col.addWidget(label(tr("home.hero.body"), "PageSubtitle", wrap=True))
        btns = QHBoxLayout()
        btns.setSpacing(10)
        btns.addWidget(button(tr("home.hero.add_folder"), "folder_plus", "Primary", on_click=self.win.choose_folder))
        btns.addWidget(button(tr("home.hero.try_samples"), "sparkle", on_click=self._samples))
        btns.addStretch(1)
        col.addSpacing(4)
        col.addLayout(btns)
        priv = QHBoxLayout()
        priv.setSpacing(8)
        ic = QLabel()
        ic.setPixmap(icons.pixmap("shield", pal.success, 16))
        priv.addWidget(ic)
        priv.addWidget(label(tr("home.hero.privacy"), "Muted"))
        priv.addStretch(1)
        col.addLayout(priv)
        row.addLayout(col, 1)
        hero.body.addLayout(row)
        self.container.addWidget(hero)

        steps = QHBoxLayout()
        steps.setSpacing(16)
        for i, (icon_name, k) in enumerate((("folder_plus", "home.step1"), ("search", "home.step2"), ("radar", "home.step3")), 1):
            card = Card(margins=20, spacing=8)
            top = QHBoxLayout()
            num = Pill(str(i), "accent")
            top.addWidget(num)
            ic2 = QLabel()
            ic2.setPixmap(icons.pixmap(icon_name, pal.accent, 20))
            top.addWidget(ic2)
            top.addStretch(1)
            card.body.addLayout(top)
            card.body.addWidget(label(tr(f"{k}.title"), "SectionTitle"))
            card.body.addWidget(label(tr(f"{k}.body"), "Muted", wrap=True))
            card.body.addStretch(1)
            steps.addWidget(card, 1)
        self.container.addLayout(steps)

    def _samples(self) -> None:
        draft = self.c.install_samples()
        if draft:
            self.win.pages[2].set_sample_draft(draft)

    # ------------------------------------------------------------------ dashboard
    def populate(self) -> None:
        clear_layout(self.container)
        stats = self.c.db.stats()
        has_sources = bool(self.c.settings.folders or self.c.settings.files)
        if not has_sources and stats["documents"] == 0:
            self._hero()
            return
        self.header.show()
        pal = theme.current()

        quick = QHBoxLayout()
        quick.setSpacing(10)
        self.quick_search = QLineEdit()
        self.quick_search.setObjectName("BigSearch")
        self.quick_search.setPlaceholderText(tr("home.quick.placeholder"))
        self.quick_search.setAccessibleName(tr("home.quick.placeholder"))
        self.quick_search.addAction(icons.icon("search"), QLineEdit.LeadingPosition)
        self.quick_search.returnPressed.connect(self._quick_search)
        quick.addWidget(self.quick_search, 1)
        quick.addWidget(button(tr("home.quick.check"), "radar", "Primary", on_click=self.win.choose_draft))
        quick.addWidget(button(tr("home.quick.add"), "folder_plus", on_click=self.win.choose_folder))
        self.container.addLayout(quick)

        grid = QGridLayout()
        grid.setSpacing(14)
        tiles = [
            (tr("home.stat.documents"), "file", pal.accent, stats["indexed"], lambda: self.win.goto(5)),
            (tr("home.stat.passages"), "search", pal.info, stats["passages"], lambda: self.win.goto(1)),
            (tr("home.stat.facts"), "metrics", pal.success, stats["facts"], lambda: self.win.goto(3)),
            (tr("home.stat.inconsistent"), "alert", pal.amber, "…", lambda: self.win.goto(3)),
        ]
        for i, (text, ic, color, value, go) in enumerate(tiles):
            t = StatTile(text, ic, color)
            t.set_value(value)
            t.setCursor(Qt.PointingHandCursor)
            t.clicked.connect(go)
            grid.addWidget(t, 0, i)
            if i == 3:
                self.inconsistent_tile = t
        self.container.addLayout(grid)
        self._load_inconsistent()

        if stats["problems"]:
            warn = Card(margins=14)
            r = QHBoxLayout()
            ic = QLabel()
            ic.setPixmap(icons.pixmap("alert", pal.amber, 18))
            r.addWidget(ic)
            r.addWidget(label(tr("home.problems", n=stats["problems"]), "Strong"), 1)
            r.addWidget(button(tr("home.view_library"), "chevron", "Subtle", on_click=lambda: self.win.pages[5].show_problems()))
            warn.body.addLayout(r)
            self.container.addWidget(warn)

        cols = QHBoxLayout()
        cols.setSpacing(16)
        checks = Card(tr("home.recent_checks"))
        rows = self.c.db.recent_checks(6)
        if not rows:
            checks.body.addWidget(label(tr("home.no_checks"), "Muted", wrap=True))
        for name, path, when, conflicts, confirmed, _new in rows:
            r = QHBoxLayout()
            r.setSpacing(10)
            ic = QLabel()
            ic.setPixmap(icons.pixmap("radar", pal.text2, 16))
            r.addWidget(ic)
            colw = QVBoxLayout()
            colw.setSpacing(0)
            colw.addWidget(label(bidi(name), "Strong"))
            colw.addWidget(label("\u200e" + when, "Faint"))
            r.addLayout(colw, 1)
            r.addWidget(Pill(tr("home.check_row", conflicts=conflicts, confirmed=confirmed),
                             "medium" if conflicts else "ok"))
            if path and os.path.exists(path):
                b = button("", "refresh", "Subtle", tooltip=tr("radar.title"), on_click=lambda p=path: self.c.check_draft(p))
                r.addWidget(b)
            checks.body.addLayout(r)
        checks.body.addStretch(1)
        cols.addWidget(checks, 1)

        recent = Card(tr("home.recent_docs"))
        docs = self.c.db.recent_documents(7)
        if not docs:
            recent.body.addWidget(label(tr("home.no_docs"), "Muted"))
        for d in docs:
            r = QHBoxLayout()
            r.setSpacing(10)
            r.addWidget(TypeBadge(d.ext))
            nm = label(bidi(d.name))
            nm.setToolTip(d.path)
            r.addWidget(nm, 1)
            r.addWidget(label("\u200e" + d.indexed_at[:16], "Faint"))
            recent.body.addLayout(r)
        recent.body.addStretch(1)
        cols.addWidget(recent, 1)
        self.container.addLayout(cols)
        self.attention = Card(tr("home.attention"))
        self.attention_list = QVBoxLayout()
        self.attention_list.setSpacing(6)
        self.attention.body.addLayout(self.attention_list)
        self.container.addWidget(self.attention)

    def _load_inconsistent(self) -> None:
        tol = self.c.settings.tolerance_pct
        db = self.c.db

        def work():
            return [g for g in radar.audit_library(db.all_claims(), tol) if not g.consistent]

        def done(varies):
            tile = getattr(self, "inconsistent_tile", None)
            if alive(tile):
                tile.set_value(len(varies))
            lst = getattr(self, "attention_list", None)
            if lst is None or not alive(getattr(self, "attention", None)):
                return
            pal = theme.current()
            if not varies:
                lst.addWidget(label(tr("home.attention_none"), "Muted", wrap=True))
                return
            for g in sorted(varies, key=lambda g: -g.spread_percent)[:5]:
                r = QHBoxLayout()
                r.setSpacing(10)
                ic = QLabel()
                ic.setPixmap(icons.pixmap("alert", pal.amber, 16))
                r.addWidget(ic)
                r.addWidget(label(g.label, "Strong"), 1)
                r.addWidget(label(tr("home.attention_row", docs=g.doc_count, spread=f"{g.spread_percent:g}"), "Muted"))
                r.addWidget(button("", "chevron", "Subtle", tooltip=tr("home.view_metrics"), on_click=lambda: self.win.goto(3)))
                lst.addLayout(r)

        run_in_background(work, done)

    def _quick_search(self) -> None:
        q = self.quick_search.text().strip()
        if q:
            self.win.goto(1)
            self.win.pages[1].run_query(q)
