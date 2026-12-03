"""Debounced folder watching.

File-system events arrive in bursts (an editor saving a document can produce several
"modified" events, temporary files and renames). Events are collected here and released
only after a path has been quiet for ``settle_seconds``, so each save is indexed once and
half-written files are not read.
"""
from __future__ import annotations

import logging
import os
import threading
import time
from typing import Dict, List, Optional, Sequence, Set, Tuple

from .parser import is_supported

logger = logging.getLogger(__name__)

try:  # watchdog is optional at runtime: without it the app still works (manual rescans)
    from watchdog.events import FileSystemEventHandler
    from watchdog.observers import Observer

    WATCHDOG_AVAILABLE = True
except Exception:  # pragma: no cover
    FileSystemEventHandler = object  # type: ignore[assignment,misc]
    Observer = None  # type: ignore[assignment]
    WATCHDOG_AVAILABLE = False


class _Handler(FileSystemEventHandler):  # type: ignore[misc]
    def __init__(self, owner: "FolderWatcher"):
        super().__init__()
        self.owner = owner

    def on_any_event(self, event) -> None:  # noqa: D401
        try:
            etype = event.event_type
            if etype in ("opened", "closed_no_write"):
                return
            src = os.fsdecode(event.src_path)
            if event.is_directory:
                if etype in ("deleted", "moved"):
                    self.owner._push(src, "dir_removed")
                if etype == "moved":
                    self.owner._push(os.fsdecode(event.dest_path), "dir_added")
                elif etype == "created":
                    self.owner._push(src, "dir_added")
                return
            if etype == "moved":
                if is_supported(src):
                    self.owner._push(src, "removed")
                dest = os.fsdecode(event.dest_path)
                if is_supported(dest):
                    self.owner._push(dest, "changed")
                return
            if not is_supported(src):
                return
            self.owner._push(src, "removed" if etype == "deleted" else "changed")
        except Exception:  # never let an exception kill the observer thread
            logger.exception("Watcher event handling failed")


class FolderWatcher:
    def __init__(self, settle_seconds: float = 2.0):
        self.settle_seconds = settle_seconds
        self._observer = None
        self._pending: Dict[str, Tuple[str, float]] = {}
        self._lock = threading.Lock()
        self.failed_folders: Set[str] = set()
        self.watched_folders: List[str] = []

    @property
    def available(self) -> bool:
        return WATCHDOG_AVAILABLE

    def start(self, folders: Sequence[str]) -> None:
        self.stop()
        self.failed_folders = set()
        self.watched_folders = []
        if not WATCHDOG_AVAILABLE:
            self.failed_folders = set(folders)
            return
        valid = [f for f in folders if os.path.isdir(f)]
        if not valid:
            return
        obs = Observer()
        handler = _Handler(self)
        for folder in valid:
            try:
                obs.schedule(handler, folder, recursive=True)
                self.watched_folders.append(folder)
            except Exception as exc:
                logger.warning("Cannot watch %s: %s", folder, exc)
                self.failed_folders.add(folder)
        try:
            obs.daemon = True
            obs.start()
            self._observer = obs
        except Exception as exc:
            logger.warning("Folder watching unavailable: %s", exc)
            self.failed_folders.update(valid)
            self.watched_folders = []

    def stop(self) -> None:
        obs, self._observer = self._observer, None
        if obs is not None:
            try:
                obs.stop()
                obs.join(timeout=3.0)
            except Exception:
                logger.debug("Observer stop failed", exc_info=True)
        with self._lock:
            self._pending.clear()

    def _push(self, path: str, kind: str) -> None:
        with self._lock:
            prev = self._pending.get(path)
            if prev and prev[0] == "removed" and kind == "changed":
                kind = "changed"  # deleted then recreated (atomic save) -> re-index
            self._pending[path] = (kind, time.monotonic())

    def take_settled(self, now: Optional[float] = None) -> Tuple[List[str], List[str], List[str], List[str]]:
        """Return (changed files, removed files, removed folders, added folders) that have settled."""
        now = time.monotonic() if now is None else now
        changed: List[str] = []
        removed: List[str] = []
        dirs_removed: List[str] = []
        dirs_added: List[str] = []
        with self._lock:
            for path, (kind, ts) in list(self._pending.items()):
                if now - ts < self.settle_seconds:
                    continue
                del self._pending[path]
                if kind == "changed":
                    changed.append(path)
                elif kind == "removed":
                    removed.append(path)
                elif kind == "dir_removed":
                    dirs_removed.append(path)
                elif kind == "dir_added":
                    dirs_added.append(path)
        return changed, removed, dirs_removed, dirs_added

    def has_pending(self) -> bool:
        with self._lock:
            return bool(self._pending)
