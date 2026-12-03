# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec for NexusGraph Pro (one-folder, windowed, no UPX).
# Run from the Source folder:  pyinstaller --clean --noconfirm packaging\NexusGraphPro.spec
import os
import sys
from pathlib import Path
from importlib.metadata import distribution

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))
SRC = os.path.join(ROOT, "src")
ICON = os.path.join(ROOT, "assets", "NexusGraphPro.ico")
VERSION_FILE = os.path.join(ROOT, "packaging", "version_info.txt")
IS_WIN = sys.platform == "win32"
if IS_WIN:
    system = Path(os.environ["SystemRoot"])
    os.environ["PATH"] = os.pathsep.join(map(str, (Path(sys.executable).parent,
        Path(sys.base_prefix), Path(sys.base_prefix, "DLLs"), system / "System32", system)))

datas = [
    (os.path.join(SRC, "nexusgraph", "privacy-policy.html"), "nexusgraph"),
    (os.path.join(ROOT, "packaging", "notices"), "notices"),
    (os.path.join(SRC, "nexusgraph", "samples"), os.path.join("nexusgraph", "samples")),
]

for name in ("numpy", "pypdf", "pypdfium2", "python-docx", "openpyxl", "python-pptx",
             "watchdog", "defusedxml", "lxml", "pillow", "xlsxwriter", "et-xmlfile",
             "typing-extensions", "packaging", "pyinstaller", "shiboken6", "PySide6_Essentials"):
    dist = distribution(name)
    for entry in dist.files or ():
        parts = Path(entry).parts
        if any(p.lower() in ("licenses", "build_licenses") for p in parts) or (
                ".dist-info" in str(entry) and entry.name.lower().startswith(("license", "licence", "copying", "notice"))):
            dest = Path("notices", name, *parts[1:-1])
            datas.append((str(dist.locate_file(entry)), str(dest)))
python_license = Path(sys.base_prefix, "LICENSE.txt")
if not python_license.exists():
    raise FileNotFoundError(python_license)
datas.append((str(python_license), "notices/python"))

hiddenimports = [
    "PySide6.QtSvg",
    "PySide6.QtNetwork",
    "openpyxl.cell._writer",
    "defusedxml",
    "watchdog.observers",
    "watchdog.observers.read_directory_changes",
    "watchdog.observers.inotify",
    "watchdog.observers.polling",
]

excludes = [
    "tkinter", "matplotlib", "scipy", "pandas", "pytest", "IPython", "notebook",
    "PySide6.QtWebEngineCore", "PySide6.QtWebEngineWidgets", "PySide6.QtWebEngineQuick", "PySide6.QtWebChannel",
    "PySide6.Qt3DCore", "PySide6.Qt3DRender", "PySide6.Qt3DInput", "PySide6.Qt3DExtras", "PySide6.Qt3DAnimation",
    "PySide6.QtMultimedia", "PySide6.QtMultimediaWidgets", "PySide6.QtQuick", "PySide6.QtQuick3D",
    "PySide6.QtQml", "PySide6.QtQuickWidgets", "PySide6.QtCharts", "PySide6.QtDataVisualization",
    "PySide6.QtBluetooth", "PySide6.QtPositioning", "PySide6.QtLocation", "PySide6.QtSensors",
    "PySide6.QtSerialPort", "PySide6.QtSql", "PySide6.QtTest", "PySide6.QtPdf", "PySide6.QtPdfWidgets",
    "PySide6.QtDesigner", "PySide6.QtHelp", "PySide6.QtOpenGL", "PySide6.QtOpenGLWidgets",
    "PySide6.QtRemoteObjects", "PySide6.QtScxml", "PySide6.QtSpatialAudio", "PySide6.QtTextToSpeech",
    "PySide6.QtWebSockets", "PySide6.QtHttpServer", "PySide6.QtNfc", "PySide6.QtGraphs",
]

a = Analysis(
    [os.path.join(SRC, "nexusgraph", "__main__.py")],
    pathex=[SRC],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=1,
)

# python-docx opens default.docx. Its redundant unpacked source tree contains
# [Content_Types].xml, a reserved OPC part name that MakeAppx rejects.
a.datas = [row for row in a.datas if "default-docx-template" not in Path(row[0]).parts]
# Qt imports the unversioned Windows ICU API. A build host may have a different
# icuuc.dll on PATH whose symbols carry version suffixes and cannot satisfy Qt.
if IS_WIN:
    unused_qt = {"qpdf.dll", "qt6pdf.dll", "qtvirtualkeyboardplugin.dll", "qt6virtualkeyboard.dll",
                 "qt6qml.dll", "qt6qmlmeta.dll", "qt6qmlmodels.dll", "qt6qmlworkerscript.dll", "qt6quick.dll"}
    a.binaries = [row for row in a.binaries
                  if Path(row[0]).name.lower() not in unused_qt | {"icuuc.dll", "icuin.dll"}
                  and not Path(row[0]).name.lower().startswith("icudt")]
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name="NexusGraphPro",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,  # UPX-packed binaries trigger antivirus false positives and Store certification issues
    console=False,
    manifest=os.path.join(SPECPATH, "NexusGraphPro.exe.manifest") if IS_WIN else None,
    disable_windowed_traceback=False,
    icon=ICON if IS_WIN and os.path.exists(ICON) else None,
    version=VERSION_FILE if IS_WIN and os.path.exists(VERSION_FILE) else None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name="NexusGraphPro",
)
