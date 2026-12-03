# NexusGraph Pro

A local Windows application for people comparing figures across project documents. Add a folder or individual files, search extracted passages in English or Arabic, explore the Knowledge Map, and check a draft in Contradiction Radar. The interface supports light and dark themes and Arabic right-to-left navigation. PDFs require a text layer.

The application entry point is src/nexusgraph/__main__.py. PySide6 provides the interface, SQLite stores the local index, and parsing runs in a separate process. The demonstration documents under src/nexusgraph/samples contain synthetic project data.

## Development on Windows x64

From the repository root in PowerShell 7:

```powershell
py -3.12 -m venv Build\venv
.\Build\venv\Scripts\python.exe -m pip install -r Source\requirements-windows-x64.lock
$env:PYTHONUTF8 = '1'
.\Build\venv\Scripts\python.exe -m pytest -q Source\tests
$env:PYTHONPATH = (Resolve-Path Source\src).Path
.\Build\venv\Scripts\python.exe -m nexusgraph
```

For packaging, run Source/packaging/build_store.ps1 with the confirmed identity documented in the build guide. Keep StoreAssets/ManifestAssets alongside Source. The packaged product includes the runtime, sample library and upstream notices.
