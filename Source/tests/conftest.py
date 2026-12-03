import os
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

SAMPLES = SRC / "nexusgraph" / "samples"


@pytest.fixture
def data_dir(tmp_path, monkeypatch):
    d = tmp_path / "appdata"
    d.mkdir()
    monkeypatch.setenv("NEXUSGRAPH_DATA_DIR", str(d))
    return d


@pytest.fixture
def sample_library(tmp_path):
    dest = tmp_path / "Library"
    shutil.copytree(SAMPLES / "library", dest)
    return dest


@pytest.fixture
def sample_draft(tmp_path):
    dest = tmp_path / "Drafts"
    shutil.copytree(SAMPLES / "drafts", dest)
    return dest / "Draft_Investor_Update.docx"


@pytest.fixture
def db(tmp_path):
    from nexusgraph.core.database import LibraryDB

    d = LibraryDB(tmp_path / "lib.db")
    yield d
    d.close_all()


@pytest.fixture
def service(db):
    from nexusgraph.core.indexer import IndexService
    from nexusgraph.core.safe_parse import ParserProcess

    return IndexService(db, ParserProcess(in_process=True))


@pytest.fixture(scope="session")
def qapp():
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app
