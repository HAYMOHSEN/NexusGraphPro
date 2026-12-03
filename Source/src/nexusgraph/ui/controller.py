"""Application controller: owns the engine, background work, settings, window and tray."""
from __future__ import annotations

import logging
import os
import shutil
from typing import List, Optional, Sequence

from PySide6.QtCore import QObject, QTimer, Signal
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from .. import APP_NAME, i18n, paths
from ..core.database import LibraryDB, path_key
from ..core.indexer import IndexService, ScanSummary
from ..core.models import RadarResult
from ..core.parser import is_supported
from ..core.safe_parse import ParserProcess
from ..core.watcher import FolderWatcher
from ..i18n import tr
from ..settings import Settings, SettingsStore
from . import brand, theme
from .workers import IndexThread, run_in_background

logger = logging.getLogger(__name__)


def _is_inside(child: str, parent: str) -> bool:
    c = path_key(child).rstrip("\\/")
    p = path_key(parent).rstrip("\\/")
    return c == p or c.startswith(p + os.sep)


class AppController(QObject):
    library_changed = Signal()
    busy_changed = Signal(bool)
    progress = Signal(int, int, str)
    radar_started = Signal(str)
    radar_finished = Signal(object)
    sources_changed = Signal()
    settings_applied = Signal()

    def __init__(self, app: QApplication, store: SettingsStore, settings: Settings, migrated: bool = False):
        super().__init__()
        self.app = app
        self.store = store
        self.settings = settings
        self.migrated = migrated
        self.db = LibraryDB(paths.db_path())
        self.index_parser = ParserProcess()
        self.radar_parser = ParserProcess()
        common = dict(
            max_file_mb=lambda: self.settings.max_file_mb,
            skip_hidden=lambda: self.settings.skip_hidden,
            excluded=lambda: {path_key(p) for p in self.settings.excluded},
        )
        self.index_service = IndexService(self.db, self.index_parser, **common)
        self.radar_service = IndexService(self.db, self.radar_parser, **common)
        self.indexer = IndexThread(self.index_service)
        self.indexer.progress.connect(self.progress)
        self.indexer.busy_changed.connect(self.busy_changed)
        self.indexer.job_done.connect(self._on_job_done)
        self.indexer.library_changed.connect(self._schedule_library_changed)
        self.indexer.failed.connect(self._on_job_failed)
        self.watcher = FolderWatcher()
        self.watch_paused = False
        self._watch_timer = QTimer(self)
        self._watch_timer.setInterval(1000)
        self._watch_timer.timeout.connect(self._flush_watcher)
        self._lib_timer = QTimer(self)
        self._lib_timer.setSingleShot(True)
        self._lib_timer.setInterval(300)
        self._lib_timer.timeout.connect(self.library_changed)
        self.window = None
        self.tray: Optional[QSystemTrayIcon] = None
        self.last_radar: Optional[RadarResult] = None
        self.radar_busy = False
        self._quitting = False

    # ------------------------------------------------------------------ startup / shutdown
    def start(self, show_window: bool = True) -> None:
        self.apply_appearance()
        self._create_window()
        self._create_tray()
        if show_window:
            self.window.show_and_raise()
        self.indexer.start()
        self.restart_watcher()
        self._watch_timer.start()
        if self.db.recovered:
            self.window.toast(tr("toast.recovered"), "warning", timeout_ms=9000)
        if self.migrated:
            self.window.toast(tr("toast.migrated"), "success")
        if self.settings.folders or self.settings.files:
            self.indexer.enqueue("scan_all", list(self.settings.folders), list(self.settings.files))

    def quit(self) -> None:
        if self._quitting:
            return
        self._quitting = True
        logger.info("Shutting down")
        try:
            if self.window is not None:
                self.settings.window_geometry = bytes(self.window.saveGeometry().toHex()).decode()
                self.store.save(self.settings)
        except Exception:
            logger.exception("Could not save window state")
        self._watch_timer.stop()
        self.watcher.stop()
        self.indexer.stop(5000)
        from PySide6.QtCore import QThreadPool

        QThreadPool.globalInstance().waitForDone(4000)  # let background searches/checks finish first
        for p in (self.index_parser, self.radar_parser):
            try:
                p.close()
            except Exception:
                pass
        self.db.shutdown()
        if self.tray is not None:
            self.tray.hide()
        self.app.quit()

    # ------------------------------------------------------------------ appearance & window
    def apply_appearance(self) -> None:
        lang = i18n.resolve_language(self.settings.language)
        i18n.set_language(lang)
        from PySide6.QtCore import Qt

        self.app.setLayoutDirection(Qt.RightToLeft if lang == "ar" else Qt.LeftToRight)
        theme.apply(self.app, self.settings.theme)

    def _create_window(self, page: int = 0) -> None:
        from .main_window import MainWindow

        self.window = MainWindow(self)
        if self.settings.window_geometry:
            try:
                from PySide6.QtCore import QByteArray

                self.window.restoreGeometry(QByteArray.fromHex(self.settings.window_geometry.encode()))
            except Exception:
                pass
        self.window.goto(page)

    def recreate_window(self) -> None:
        """Rebuild the UI after a language or theme change (keeps engine state)."""
        old = self.window
        page = old.current_page() if old is not None else 0
        geo = old.saveGeometry() if old is not None else None
        visible = old.isVisible() if old is not None else True
        self.apply_appearance()
        self._create_window(page)
        if geo is not None:
            self.window.restoreGeometry(geo)
        if visible:
            self.window.show_and_raise()
        if old is not None:
            old.hide()
            old.deleteLater()
        self._rebuild_tray_menu()
        self.settings_applied.emit()

    def on_system_theme_changed(self) -> None:
        if self.settings.theme == "system":
            self.recreate_window()

    def show_window(self) -> None:
        if self.window is not None:
            self.window.show_and_raise()

    def on_window_close(self, event) -> None:
        if self._quitting:
            event.accept()
            return
        if self.settings.close_to_tray and self.tray is not None and QSystemTrayIcon.isSystemTrayAvailable():
            event.ignore()
            self.window.hide()
            if not self.settings.tray_hint_shown:
                self.tray.showMessage(APP_NAME, tr("tray.hint"), brand.app_icon(), 8000)
                self.settings.tray_hint_shown = True
                self.store.save(self.settings)
        else:
            event.ignore()
            self.quit()

    # ------------------------------------------------------------------ tray
    def _create_tray(self) -> None:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            logger.info("No notification area available; closing the window quits the app")
            return
        self.tray = QSystemTrayIcon(brand.app_icon(), self)
        self.tray.setToolTip(f"{APP_NAME} — {tr('app.tagline')}")
        self.tray.activated.connect(self._on_tray_activated)
        self._rebuild_tray_menu()
        self.tray.show()

    def _rebuild_tray_menu(self) -> None:
        if self.tray is None:
            return
        menu = QMenu()
        a_open = QAction(tr("tray.open"), menu)
        a_open.triggered.connect(self.show_window)
        a_check = QAction(tr("tray.check"), menu)
        a_check.triggered.connect(lambda: (self.show_window(), self.window.choose_draft()))
        a_pause = QAction(tr("tray.resume") if self.watch_paused else tr("tray.pause"), menu)
        a_pause.triggered.connect(self.toggle_watch_pause)
        a_quit = QAction(tr("tray.quit"), menu)
        a_quit.triggered.connect(self.quit)
        for a in (a_open, a_check):
            menu.addAction(a)
        menu.addSeparator()
        menu.addAction(a_pause)
        menu.addSeparator()
        menu.addAction(a_quit)
        old = self.tray.contextMenu()
        self.tray.setContextMenu(menu)
        self._tray_menu = menu
        if old is not None:
            old.deleteLater()

    def _on_tray_activated(self, reason) -> None:
        if reason in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick):
            self.show_window()

    # ------------------------------------------------------------------ settings
    def save_settings(self) -> bool:
        ok = self.store.save(self.settings)
        if not ok and self.window is not None:
            self.window.toast(tr("settings.save_failed"), "error")
        return ok

    def update_setting(self, name: str, value) -> None:
        if getattr(self.settings, name) == value:
            return
        setattr(self.settings, name, value)
        self.settings.validate()
        self.save_settings()
        if name in ("theme", "language"):
            QTimer.singleShot(0, self.recreate_window)
        elif name in ("auto_watch",):
            self.restart_watcher()
        elif name in ("tolerance_pct", "graph_max_concepts"):
            self._schedule_library_changed()

    def reset_settings(self) -> None:
        keep = (list(self.settings.folders), list(self.settings.files), list(self.settings.excluded))
        self.settings = Settings()
        self.settings.folders, self.settings.files, self.settings.excluded = keep
        self.settings.onboarding_done = True
        self.save_settings()
        self.restart_watcher()
        QTimer.singleShot(0, self.recreate_window)

    # ------------------------------------------------------------------ sources
    def add_folder(self, folder: str) -> bool:
        folder = os.path.abspath(folder)
        if not os.path.isdir(folder):
            return False
        for existing in self.settings.folders:
            if path_key(existing) == path_key(folder):
                self.window.toast(tr("toast.already"), "info")
                return False
            if _is_inside(folder, existing):
                self.window.toast(tr("toast.inside", parent=os.path.basename(existing) or existing), "info")
                return False
        # a new parent folder replaces folders it contains
        self.settings.folders = [f for f in self.settings.folders if not _is_inside(f, folder)] + [folder]
        self.settings.files = [f for f in self.settings.files if not _is_inside(f, folder)]
        self.settings.excluded = [e for e in self.settings.excluded if not _is_inside(e, folder)]
        self.settings.onboarding_done = True
        self.save_settings()
        self.restart_watcher()
        self.indexer.enqueue("scan_folder", folder)
        self.sources_changed.emit()
        self.window.toast(tr("toast.folder_added"), "success")
        return True

    def add_files(self, files: Sequence[str]) -> int:
        added: List[str] = []
        for f in files:
            f = os.path.abspath(f)
            if not os.path.isfile(f) or not is_supported(f):
                continue
            if any(_is_inside(f, d) for d in self.settings.folders):
                self.settings.excluded = [e for e in self.settings.excluded if path_key(e) != path_key(f)]
                added.append(f)
                continue
            if all(path_key(f) != path_key(x) for x in self.settings.files):
                self.settings.files.append(f)
            added.append(f)
        if not added:
            self.window.toast(tr("toast.unsupported"), "warning")
            return 0
        self.settings.onboarding_done = True
        self.save_settings()
        self.indexer.enqueue("index_paths", added, False)
        self.sources_changed.emit()
        self.window.toast(tr("toast.files_added", n=len(added)), "success")
        return len(added)

    def remove_source(self, source: str) -> None:
        k = path_key(source)
        if any(path_key(f) == k for f in self.settings.folders):
            self.settings.folders = [f for f in self.settings.folders if path_key(f) != k]
            self.settings.excluded = [e for e in self.settings.excluded if not _is_inside(e, source)]
            self.indexer.enqueue("remove_folder", source)
        else:
            self.settings.files = [f for f in self.settings.files if path_key(f) != k]
            self.indexer.enqueue("remove_paths", [source])
        self.save_settings()
        self.restart_watcher()
        self.sources_changed.emit()
        self.window.toast(tr("toast.source_removed"), "success")

    def remove_documents(self, docs: Sequence[tuple]) -> None:
        """docs: (id, path). Files inside a watched folder are excluded from future scans."""
        ids = []
        for doc_id, p in docs:
            ids.append(doc_id)
            if any(_is_inside(p, d) for d in self.settings.folders):
                if all(path_key(e) != path_key(p) for e in self.settings.excluded):
                    self.settings.excluded.append(p)
            self.settings.files = [f for f in self.settings.files if path_key(f) != path_key(p)]
        self.save_settings()
        self.indexer.enqueue("remove_ids", ids)
        self.sources_changed.emit()

    def restore_excluded(self) -> None:
        restored = list(self.settings.excluded)
        self.settings.excluded = []
        self.save_settings()
        if restored:
            self.indexer.enqueue("index_paths", restored, False)
        self.sources_changed.emit()

    def rescan_all(self) -> None:
        self.indexer.enqueue("scan_all", list(self.settings.folders), list(self.settings.files))

    def reindex(self, paths_: Sequence[str]) -> None:
        self.indexer.enqueue("index_paths", list(paths_), True)

    def rebuild_index(self) -> None:
        self.indexer.cancel()
        self.indexer.enqueue("rebuild", list(self.settings.folders), list(self.settings.files))
        self.window.toast(tr("toast.rebuilding"), "info")

    def clear_library(self) -> None:
        self.indexer.cancel()
        self.settings.folders, self.settings.files, self.settings.excluded = [], [], []
        self.save_settings()
        self.restart_watcher()
        self.indexer.enqueue("clear")
        self.sources_changed.emit()
        self.window.toast(tr("toast.cleared"), "success")

    def cancel_indexing(self) -> None:
        self.indexer.cancel()
        self.window.toast(tr("progress.cancelled"), "info")

    def _sample_names(self):
        if i18n.language() == "ar":
            return "library_ar", "drafts_ar", "المكتبة", "المسودات"
        return "library", "drafts", "Library", "Drafts"

    def install_samples(self) -> Optional[str]:
        """Copy the bundled sample library (in the UI language) to Documents and add it. Returns the draft path."""
        src = paths.samples_dir()
        lib_src, drafts_src, lib_name, drafts_name = self._sample_names()
        dest_root = paths.documents_dir() / "NexusGraph Pro Samples"
        try:
            for sub, name in ((lib_src, lib_name), (drafts_src, drafts_name)):
                target = dest_root / name
                target.mkdir(parents=True, exist_ok=True)
                for f in (src / sub).iterdir():
                    if f.is_file():
                        try:
                            with f.open("rb") as source, (target / f.name).open("xb") as dest:
                                shutil.copyfileobj(source, dest)
                        except FileExistsError:
                            continue  # Preserve the user's edited copy.
        except OSError as exc:
            logger.exception("Could not copy samples")
            self.window.toast(tr("toast.samples_failed", err=exc.strerror or str(exc)), "error")
            return None
        lib = str(dest_root / lib_name)
        if not any(path_key(f) == path_key(lib) for f in self.settings.folders):
            self.settings.folders.append(lib)
        self.settings.onboarding_done = True
        self.save_settings()
        self.restart_watcher()
        self.indexer.enqueue("scan_folder", lib)
        self.sources_changed.emit()
        self.window.toast(tr("toast.samples"), "success")
        return self.sample_draft_path()

    def sample_draft_path(self) -> Optional[str]:
        d = paths.documents_dir() / "NexusGraph Pro Samples" / self._sample_names()[3]
        drafts = sorted(d.glob("*.docx")) if d.exists() else []
        return str(drafts[0]) if drafts else None

    # ------------------------------------------------------------------ watching
    def restart_watcher(self) -> None:
        if self.settings.auto_watch and not self.watch_paused and self.settings.folders:
            self.watcher.start(self.settings.folders)
            if self.watcher.failed_folders and self.window is not None:
                self.window.toast(tr("toast.watch_failed", n=len(self.watcher.failed_folders)), "warning")
        else:
            self.watcher.stop()
        self.sources_changed.emit()

    def toggle_watch_pause(self) -> None:
        self.watch_paused = not self.watch_paused
        self.restart_watcher()
        if not self.watch_paused:
            self.rescan_all()
        self._rebuild_tray_menu()

    def is_watching(self, folder: str) -> bool:
        return any(path_key(folder) == path_key(f) for f in self.watcher.watched_folders)

    def _flush_watcher(self) -> None:
        changed, removed, dirs_removed, dirs_added = self.watcher.take_settled()
        if not (changed or removed or dirs_removed or dirs_added):
            return
        logger.info("Watcher: %d changed, %d removed, %d folders removed, %d folders added",
                    len(changed), len(removed), len(dirs_removed), len(dirs_added))
        self.indexer.enqueue("watch_update", changed, removed, dirs_removed, dirs_added)

    # ------------------------------------------------------------------ background results
    def _schedule_library_changed(self) -> None:
        self._lib_timer.start()

    def _on_job_failed(self, msg: str) -> None:
        if self.window is not None:
            self.window.toast(tr("error.db") if "sqlite" in msg.lower() or "database" in msg.lower() else tr("error.body"), "error")

    def _on_job_done(self, kind: str, summary: ScanSummary) -> None:
        if self.window is None or summary is None:
            return
        if kind in ("scan_all", "scan_folder", "rebuild") and not summary.cancelled:
            if summary.indexed or summary.removed or summary.problems or kind != "scan_all":
                self.window.set_status_message(
                    tr("progress.done", indexed=summary.indexed, removed=summary.removed, problems=summary.problems))
        if kind == "watch_update" and summary.changed_paths and self.settings.live_alerts:
            self._live_check(summary.changed_paths)

    def _live_check(self, changed: List[str]) -> None:
        tol = self.settings.tolerance_pct
        svc = self.radar_service

        def work():
            out = []
            for p in changed[:20]:
                rr = svc.check_indexed_document(p, tol)
                if rr.conflicts:
                    out.append(rr)
            return out

        def done(results):
            for rr in results:
                self._notify_live(rr)

        run_in_background(work, done)

    def _notify_live(self, rr: RadarResult) -> None:
        title = tr("radar.live.title", name=rr.draft_name)
        body = tr("radar.live.body", n=len(rr.conflicts))
        if self.window is None:
            return

        def review():
            self.last_radar = rr
            self.radar_finished.emit(rr)
            self.window.goto(2)
            self.show_window()

        self.window.toast(f"{title} — {body}", "warning", tr("radar.live.view"), review, timeout_ms=12000)
        if self.tray is not None and not self.window.isVisible():
            self.tray.showMessage(title, body, brand.app_icon(), 8000)
            try:
                self.tray.messageClicked.disconnect()
            except (RuntimeError, TypeError):
                pass
            self.tray.messageClicked.connect(review)

    # ------------------------------------------------------------------ radar
    def check_draft(self, path: str) -> None:
        if self.radar_busy:
            self.window.toast(tr("radar.busy"), "info")
            return
        self.radar_busy = True
        name = os.path.basename(path)
        self.settings.last_draft_dir = os.path.dirname(path)
        self.save_settings()
        self.radar_started.emit(name)
        tol = self.settings.tolerance_pct
        run_in_background(lambda: self.radar_service.check_draft_file(path, tol), self._radar_done, self._radar_failed)

    def check_text(self, text: str) -> None:
        if self.radar_busy:
            self.window.toast(tr("radar.busy"), "info")
            return
        self.radar_busy = True
        name = tr("radar.paste.name")
        self.radar_started.emit(name)
        tol = self.settings.tolerance_pct
        run_in_background(lambda: self.radar_service.check_draft_text(text, tol, name), self._radar_done, self._radar_failed)

    def _radar_done(self, rr: RadarResult) -> None:
        self.radar_busy = False
        self.last_radar = rr
        self.radar_finished.emit(rr)
        self._schedule_library_changed()

    def _radar_failed(self, msg: str) -> None:
        self.radar_busy = False
        self.radar_finished.emit(None)
        if self.window is not None:
            self.window.toast(tr("error.body"), "error")

    def dismiss_alert(self, key: str) -> None:
        self.db.dismiss(key)
        if self.last_radar is not None:
            before = len(self.last_radar.conflicts)
            self.last_radar.conflicts = [a for a in self.last_radar.conflicts if a.key != key]
            self.last_radar.dismissed_count += before - len(self.last_radar.conflicts)
