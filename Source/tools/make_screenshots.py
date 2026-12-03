"""Capture Microsoft Store screenshots from the running application (native Qt on Windows).

Usage (from the Source folder):  python tools/make_screenshots.py en|ar <output folder>
Captures use PNG. Pixel dimensions depend on the Windows display and effective Qt scale.
The sample library in the chosen language is installed into a temporary profile first.
"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))


def main() -> None:
    lang = sys.argv[1] if len(sys.argv) > 1 else "en"
    out = Path(sys.argv[2] if len(sys.argv) > 2 else ROOT / "screenshots" / lang)
    out.mkdir(parents=True, exist_ok=True)
    tmp = Path(tempfile.mkdtemp(prefix="ngp-shots-"))
    os.environ["QT_QPA_PLATFORM"] = "windows" if sys.platform == "win32" else "offscreen"
    os.environ["QT_SCALE_FACTOR"] = "1.25"
    os.environ["HOME"] = str(tmp)
    os.environ["NEXUSGRAPH_DATA_DIR"] = str(tmp / "data")
    docs = tmp / "Documents"
    docs.mkdir()
    os.environ.pop("NEXUSGRAPH_DISPLAY_PATH_MAP", None)

    from PySide6.QtCore import QCoreApplication
    from PySide6.QtWidgets import QApplication

    from nexusgraph import paths

    paths.documents_dir = lambda: docs  # type: ignore[assignment]
    app = QApplication(sys.argv[:1])
    from nexusgraph.settings import SettingsStore
    from nexusgraph.ui.controller import AppController

    def pump(sec: float) -> None:
        end = time.time() + sec
        while time.time() < end:
            QCoreApplication.processEvents()
            time.sleep(0.01)

    def boot(theme: str):
        store = SettingsStore()
        s, mig = store.load()
        s.language, s.theme = lang, theme
        store.save(s)
        c = AppController(app, store, s, mig)
        c.start()
        w = c.window
        w.resize(1536, 864)
        pump(0.6)
        return c, w

    def idle(c) -> None:
        pump(0.4)
        while c.indexer.busy or not c.indexer._jobs.empty():
            pump(0.1)
        pump(0.8)

    def clean(w) -> None:
        for b in list(w.toaster.bars):
            b.dismiss()
        w.set_status_message("", 1)
        pump(0.3)

    def shot(w, name: str) -> None:
        clean(w)
        pm = w.grab()
        if not pm.save(str(out / name)):
            raise OSError(f"Could not save {name}")
        print(f"{name}: {pm.width()}x{pm.height()}")

    c, w = boot("light")
    shot(w, "07_welcome.png")
    draft = c.install_samples()
    idle(c)
    if not draft or c.db.stats()["indexed"] != 7:
        raise RuntimeError("Sample library did not finish indexing")
    done = []
    c.radar_finished.connect(lambda rr: done.append(rr))
    c.check_draft(draft)
    deadline = time.monotonic() + 60
    while not done and time.monotonic() < deadline:
        pump(0.1)
    if not done or not done[0].conflicts:
        raise RuntimeError("Sample draft check did not return conflicts")
    pump(0.6)
    w.goto(2)
    pump(0.8)
    radar_page = w.pages[2]
    radar_page.scroll_area.verticalScrollBar().setValue(radar_page.drop.height() + 10)
    pump(0.3)
    shot(w, "01_radar_conflicts.png")

    w.goto(1)
    w.pages[1].run_query("كفاءة المحلل" if lang == "ar" else "electrolyzer efficiency")
    pump(1.5)
    shot(w, "02_search.png")

    w.goto(3)
    pump(1.5)
    shot(w, "03_metrics_evolution.png")

    w.goto(4)
    pump(1.5)
    view = w.pages[4].view
    doc = next((n for n in view.nodes.values() if n.node.node_type == "document" and n.node.label.endswith(".docx")), None)
    if doc is not None:
        view.select_node(doc.node.node_id)
    pump(0.5)
    view.fit()
    pump(0.3)
    shot(w, "04_knowledge_map.png")

    w.goto(0)
    pump(1.2)
    shot(w, "05_overview.png")

    w.goto(5)
    pump(1.0)
    shot(w, "06_library.png")

    c.update_setting("theme", "dark")
    pump(1.2)
    w = c.window
    w.resize(1536, 864)
    w.goto(2)
    pump(0.8)
    w.pages[2].tabs.setCurrentIndex(1)
    pump(0.5)
    shot(w, "08_radar_confirmed_dark.png")
    c.quit()
    shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
