"""Background execution: the indexing thread and a small task runner."""
from __future__ import annotations

import logging
import queue
import threading
import traceback
from typing import Any, Callable, Optional

from PySide6.QtCore import QObject, QRunnable, QThread, QThreadPool, Signal

from ..core.indexer import IndexService, ScanSummary

logger = logging.getLogger(__name__)


class IndexThread(QThread):
    """Runs indexing jobs one after another, off the UI thread."""

    progress = Signal(int, int, str)
    busy_changed = Signal(bool)
    job_done = Signal(str, object)  # job kind, ScanSummary
    library_changed = Signal()
    failed = Signal(str)

    def __init__(self, service: IndexService, parent: Optional[QObject] = None):
        super().__init__(parent)
        self.service = service
        self._jobs: "queue.Queue[tuple]" = queue.Queue()
        self._cancel = threading.Event()
        self._stop = False
        self._busy = False
        self.setObjectName("NexusGraphIndexer")

    # ------------------------------------------------------------------ API (UI thread)
    def enqueue(self, kind: str, *args: Any) -> None:
        self._jobs.put((kind, args))

    def cancel(self) -> None:
        """Stop the current job and drop queued ones."""
        self._cancel.set()
        try:
            while True:
                self._jobs.get_nowait()
        except queue.Empty:
            pass
        self.service.parser.abort()

    def stop(self, timeout_ms: int = 4000) -> None:
        self._stop = True
        self.cancel()
        self._jobs.put(("__stop__", ()))
        self.wait(timeout_ms)

    @property
    def busy(self) -> bool:
        return self._busy

    # ------------------------------------------------------------------ thread body
    def run(self) -> None:  # noqa: D401
        while not self._stop:
            try:
                kind, args = self._jobs.get(timeout=0.5)
            except queue.Empty:
                continue
            if kind == "__stop__":
                break
            self._cancel.clear()
            self._set_busy(True)
            try:
                summary = self._run_job(kind, args)
                self.job_done.emit(kind, summary)
            except Exception as exc:  # keep the thread alive whatever happens
                logger.error("Indexing job %s failed:\n%s", kind, traceback.format_exc())
                self.failed.emit(f"{type(exc).__name__}: {exc}")
            finally:
                self.library_changed.emit()
                if self._jobs.empty():
                    self._set_busy(False)
        self._set_busy(False)

    def _set_busy(self, v: bool) -> None:
        if v != self._busy:
            self._busy = v
            self.busy_changed.emit(v)

    def _progress(self, done: int, total: int, name: str) -> None:
        self.progress.emit(done, total, name)

    def _run_job(self, kind: str, args: tuple) -> ScanSummary:
        svc = self.service
        if kind == "scan_all":
            folders, files = args
            self.progress.emit(0, 0, "")
            return svc.scan_sources(folders, files, self._cancel, self._progress)
        if kind == "scan_folder":
            (folder,) = args
            self.progress.emit(0, 0, "")
            return svc.scan_folder(folder, self._cancel, self._progress)
        if kind == "index_paths":
            paths, force = args
            return svc.index_paths(paths, force, self._cancel, self._progress)
        if kind == "remove_paths":
            (paths,) = args
            s = ScanSummary()
            for p in paths:
                s.removed += svc.db.remove_path(p)
            return s
        if kind == "remove_folder":
            (folder,) = args
            s = ScanSummary()
            s.removed = svc.db.remove_under(folder)
            return s
        if kind == "remove_ids":
            (ids,) = args
            s = ScanSummary()
            for i in ids:
                svc.db.remove_document(i)
                s.removed += 1
            return s
        if kind == "rebuild":
            folders, files = args
            svc.db.rebuild_empty()
            self.library_changed.emit()
            return svc.scan_sources(folders, files, self._cancel, self._progress)
        if kind == "clear":
            svc.db.clear_all()
            return ScanSummary()
        if kind == "watch_update":
            changed, removed, dirs_removed, dirs_added = args
            s = ScanSummary()
            for d in dirs_removed:
                s.removed += svc.db.remove_under(d)
            for p in removed:
                s.removed += svc.db.remove_path(p)
            paths = list(changed)
            for d in dirs_added:
                paths.extend(svc.list_folder(d))
            s.merge(svc.index_paths(paths, False, self._cancel, self._progress))
            return s
        raise ValueError(f"unknown job {kind}")


class _Emitter(QObject):
    done = Signal(object)
    error = Signal(str)


class _Task(QRunnable):
    def __init__(self, fn: Callable[[], Any], emitter: _Emitter):
        super().__init__()
        self.fn = fn
        self.emitter = emitter
        self.setAutoDelete(True)

    def run(self) -> None:
        try:
            result = self.fn()
        except Exception as exc:
            logger.error("Background task failed:\n%s", traceback.format_exc())
            try:
                self.emitter.error.emit(f"{type(exc).__name__}: {exc}")
            except RuntimeError:
                pass
            return
        try:
            self.emitter.done.emit(result)
        except RuntimeError:  # receiver already deleted
            pass


_live_emitters = set()


def run_in_background(fn: Callable[[], Any], on_done: Callable[[Any], None],
                      on_error: Optional[Callable[[str], None]] = None) -> None:
    """Run ``fn`` on the global thread pool; deliver the result on the UI thread."""
    em = _Emitter()
    _live_emitters.add(em)

    def _done(res):
        _live_emitters.discard(em)
        on_done(res)

    def _err(msg):
        _live_emitters.discard(em)
        if on_error:
            on_error(msg)

    em.done.connect(_done)
    em.error.connect(_err)
    QThreadPool.globalInstance().start(_Task(fn, em))
