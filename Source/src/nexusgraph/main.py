"""Application entry point: logging, crash safety, single instance, startup."""
from __future__ import annotations

import getpass
import hashlib
import logging
import sys
import threading
import traceback
from logging.handlers import RotatingFileHandler
from typing import List, Optional

from . import APP_ID, APP_NAME, PUBLISHER, __version__, paths

logger = logging.getLogger("nexusgraph")
_controller = None


def setup_logging() -> None:
    root = logging.getLogger()
    if any(isinstance(h, RotatingFileHandler) for h in root.handlers):
        return
    root.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s")
    try:
        fh = RotatingFileHandler(paths.logs_dir() / "nexusgraph.log", maxBytes=1_500_000, backupCount=3, encoding="utf-8")
        fh.setFormatter(fmt)
        root.addHandler(fh)
    except OSError:
        pass
    if sys.stderr is not None and not getattr(sys, "frozen", False):
        sh = logging.StreamHandler(sys.stderr)
        sh.setFormatter(fmt)
        root.addHandler(sh)
    logging.getLogger("pypdf").setLevel(logging.ERROR)
    logging.getLogger("watchdog").setLevel(logging.WARNING)


def _excepthook(exc_type, exc, tb) -> None:
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc, tb)
        return
    logger.error("Unhandled exception:\n%s", "".join(traceback.format_exception(exc_type, exc, tb)))
    try:
        from .i18n import tr

        if _controller is not None and _controller.window is not None:
            _controller.window.toast(tr("error.body"), "error", timeout_ms=8000)
    except Exception:
        pass


def _thread_excepthook(args) -> None:
    logger.error("Unhandled exception in thread %s:\n%s", getattr(args.thread, "name", "?"),
                 "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback)))


def _instance_name() -> str:
    try:
        user = getpass.getuser()
    except Exception:
        user = "user"
    digest = hashlib.sha1(f"{user}|{paths.data_dir()}".encode("utf-8")).hexdigest()[:12]
    return f"{APP_ID}-{digest}"


def main(argv: Optional[List[str]] = None) -> int:
    argv = list(argv if argv is not None else sys.argv)
    setup_logging()
    sys.excepthook = _excepthook
    threading.excepthook = _thread_excepthook
    logger.info("Starting %s %s (python %s, %s)", APP_NAME, __version__, sys.version.split()[0], sys.platform)

    from PySide6.QtCore import QCoreApplication, Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtNetwork import QLocalServer, QLocalSocket
    from PySide6.QtWidgets import QApplication

    if sys.platform == "win32" and not paths.is_packaged():
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"{PUBLISHER}.{APP_ID}")  # type: ignore[attr-defined]
        except Exception:
            pass

    QGuiApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    QCoreApplication.setOrganizationName(PUBLISHER)
    QCoreApplication.setApplicationName(APP_NAME)
    QCoreApplication.setApplicationVersion(__version__)
    app = QApplication.instance() or QApplication(argv)
    app.setQuitOnLastWindowClosed(False)

    # ---- single instance: a second launch brings the running window to the front
    name = _instance_name()
    probe = QLocalSocket()
    probe.connectToServer(name)
    if probe.waitForConnected(400):
        probe.write(b"show")
        probe.flush()
        probe.waitForBytesWritten(400)
        probe.disconnectFromServer()
        logger.info("Another instance is running; asked it to show its window")
        return 0
    server = QLocalServer()
    QLocalServer.removeServer(name)
    server.listen(name)

    from .settings import SettingsStore
    from .ui import brand
    from .ui.controller import AppController

    app.setWindowIcon(brand.app_icon())
    store = SettingsStore()
    settings, migrated = store.load()
    global _controller
    controller = AppController(app, store, settings, migrated)
    _controller = controller

    def _on_connection():
        sock = server.nextPendingConnection()
        if sock is not None:
            sock.waitForReadyRead(200)
            sock.readAll()
            sock.disconnectFromServer()
            controller.show_window()

    server.newConnection.connect(_on_connection)
    try:
        QGuiApplication.styleHints().colorSchemeChanged.connect(lambda _s: controller.on_system_theme_changed())
    except Exception:
        pass

    controller.start(show_window="--minimized" not in argv)
    code = app.exec()
    server.close()
    logger.info("Exited with code %s", code)
    return int(code)
