"""Locations of app data, logs and bundled resources (MSIX aware)."""
from __future__ import annotations

import ctypes
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import Optional

from . import APP_ID


def data_dir() -> Path:
    override = os.environ.get("NEXUSGRAPH_DATA_DIR")
    if override:
        p = Path(override)
    elif sys.platform == "win32":
        p = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / APP_ID
    else:
        p = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / APP_ID
    p.mkdir(parents=True, exist_ok=True)
    return p


def logs_dir() -> Path:
    p = data_dir() / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p


def db_path() -> Path:
    return data_dir() / "library.db"


def settings_path() -> Path:
    return data_dir() / "settings.json"


def legacy_config_path() -> Path:
    return data_dir() / "config.json"


def legacy_db_path() -> Path:
    return data_dir() / "nexusgraph.db"


@lru_cache(maxsize=1)
def package_family_name() -> Optional[str]:
    """Package family name when running as an MSIX package, else None."""
    if sys.platform != "win32":
        return None
    try:
        func = ctypes.windll.kernel32.GetCurrentPackageFamilyName  # type: ignore[attr-defined]
    except AttributeError:
        return None
    length = ctypes.c_uint32(0)
    rc = func(ctypes.byref(length), None)
    if rc != 122 or length.value == 0:  # ERROR_INSUFFICIENT_BUFFER means "packaged"
        return None
    buf = ctypes.create_unicode_buffer(length.value)
    if func(ctypes.byref(length), buf) != 0:
        return None
    return buf.value or None


def is_packaged() -> bool:
    return package_family_name() is not None


def physical_data_dir() -> Path:
    """Where Explorer can actually see the data folder.

    Packaged (MSIX) apps write %LOCALAPPDATA% into a per-package private location; other
    programs such as Explorer only see it under ...\\Packages\\<family>\\LocalCache\\Local.
    """
    pfn = package_family_name()
    if pfn:
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        candidate = base / "Packages" / pfn / "LocalCache" / "Local" / APP_ID
        if candidate.exists():
            return candidate
    return data_dir()


def documents_dir() -> Path:
    if sys.platform == "win32":
        try:
            from ctypes import wintypes

            buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
            # CSIDL_PERSONAL = 5 (Documents); honours folder redirection (e.g. OneDrive)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0 and buf.value:  # type: ignore[attr-defined]
                return Path(buf.value)
        except Exception:
            pass
    docs = Path.home() / "Documents"
    return docs if docs.exists() else Path.home()


def resource_dir() -> Path:
    """Folder of the nexusgraph package (works from source and from a frozen build)."""
    return Path(__file__).resolve().parent


def samples_dir() -> Path:
    return resource_dir() / "samples"
