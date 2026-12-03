"""Exercise the frozen Windows application extracted from the specified local MSIX."""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time


def wait_for(check, proc, seconds=90):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"Unexpected application exit {proc.returncode}")
        result = check()
        if result:
            return result
        time.sleep(0.2)
    raise TimeoutError(check.__name__)


def main(package):
    print(f"MSIX SHA256 {hashlib.sha256(package.read_bytes()).hexdigest()}", flush=True)
    user32 = ctypes.windll.user32
    with tempfile.TemporaryDirectory(prefix="nexus-release-") as tmp:
        root = Path(tmp)
        sdk = Path(os.environ["ProgramFiles(x86)"], "Windows Kits", "10", "bin")
        sdk_tools = sorted(sdk.glob("10.*/x64/makeappx.exe"),
                           key=lambda p: tuple(map(int, p.parents[1].name.split("."))))
        subprocess.run([str(sdk_tools[-1]), "unpack", "/p", str(package), "/d", str(root / "package")],
                       stdout=subprocess.DEVNULL, check=True)
        app = root / "package" / "NexusGraphPro"
        samples = app / "_internal" / "nexusgraph" / "samples"
        profile = root / "profile"
        profile.mkdir()
        folder = root / "مشروع test"
        shutil.copytree(samples / "library", folder)
        def hashes():
            return {p.name: hashlib.sha256(p.read_bytes()).digest() for p in folder.iterdir()}
        before = hashes()
        settings = profile / "settings.json"
        settings.write_text(json.dumps(dict(folders=[str(folder)], language="en", close_to_tray=False)), encoding="utf-8")
        env = dict(os.environ, NEXUSGRAPH_DATA_DIR=str(profile), QT_QPA_PLATFORM="windows")
        cmd = [str(app / "NexusGraphPro.exe")]
        for run in (1, 2):
            proc = subprocess.Popen(cmd, cwd=root, env=env)
            try:
                def window():
                    found = []
                    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
                    def visit(hwnd, unused):
                        pid = wintypes.DWORD()
                        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        title = ctypes.create_unicode_buffer(256)
                        user32.GetWindowTextW(hwnd, title, len(title))
                        if pid.value == proc.pid and title.value == "NexusGraph Pro" and user32.IsWindowVisible(hwnd):
                            found.append(hwnd)
                        return True
                    user32.EnumWindows(visit, 0)
                    return next(iter(found), None)
                hwnd = wait_for(window, proc)
                def indexed():
                    db = profile / "library.db"
                    if not db.exists():
                        return False
                    con = sqlite3.connect(db)
                    try:
                        return con.execute("SELECT COUNT(*) FROM documents WHERE status='ok'").fetchone()[0] == 7
                    except sqlite3.OperationalError:
                        return False
                    finally:
                        con.close()
                wait_for(indexed, proc)
                subprocess.run(cmd, cwd=root, env=env, timeout=15, check=True)
                user32.PostMessageW(wintypes.HWND(hwnd), 0x0010, 0, 0)
                if proc.wait(timeout=30) != 0:
                    raise RuntimeError("Window close failed")
                assert json.loads(settings.read_text(encoding="utf-8"))["window_geometry"]
                print(f"PASS launch {run}, seven indexed formats, second instance and normal quit", flush=True)
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    proc.wait(timeout=10)
        assert hashes() == before
        print("PASS source documents preserved across restart")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
