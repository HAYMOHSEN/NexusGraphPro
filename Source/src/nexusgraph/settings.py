"""Persistent user settings: validated on load, written atomically with a backup copy."""
from __future__ import annotations

import json
import logging
import os
import tempfile
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from . import paths

logger = logging.getLogger(__name__)

LANGUAGES = ("auto", "en", "ar")
THEMES = ("system", "light", "dark")


@dataclass
class Settings:
    language: str = "auto"
    theme: str = "system"
    folders: List[str] = field(default_factory=list)
    files: List[str] = field(default_factory=list)
    excluded: List[str] = field(default_factory=list)
    auto_watch: bool = True
    live_alerts: bool = True
    tolerance_pct: float = 1.0
    graph_max_concepts: int = 40
    max_file_mb: int = 100
    skip_hidden: bool = True
    close_to_tray: bool = True
    tray_hint_shown: bool = False
    onboarding_done: bool = False
    window_geometry: str = ""
    last_draft_dir: str = ""

    # ------------------------------------------------------------------ validation
    def validate(self) -> "Settings":
        if self.language not in LANGUAGES:
            self.language = "auto"
        if self.theme not in THEMES:
            self.theme = "system"
        self.folders = _clean_paths(self.folders)
        self.files = _clean_paths(self.files)
        self.excluded = _clean_paths(self.excluded)[:5000]
        self.tolerance_pct = _clamp_float(self.tolerance_pct, 0.0, 50.0, 1.0)
        self.graph_max_concepts = int(_clamp_float(self.graph_max_concepts, 10, 150, 40))
        self.max_file_mb = int(_clamp_float(self.max_file_mb, 1, 2048, 100))
        for name in ("auto_watch", "live_alerts", "skip_hidden", "close_to_tray", "tray_hint_shown", "onboarding_done"):
            setattr(self, name, bool(getattr(self, name)))
        self.window_geometry = str(self.window_geometry or "")[:4000]
        self.last_draft_dir = str(self.last_draft_dir or "")[:1000]
        return self

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Settings":
        known = {f.name for f in fields(cls)}
        s = cls()
        for k, v in data.items():
            if k in known:
                try:
                    setattr(s, k, v)
                except Exception:
                    pass
        return s.validate()


def _clamp_float(v: Any, lo: float, hi: float, default: float) -> float:
    try:
        f = float(v)
    except (TypeError, ValueError):
        return default
    if f != f:  # NaN
        return default
    return max(lo, min(hi, f))


def _clean_paths(items: Any) -> List[str]:
    out: List[str] = []
    seen = set()
    if not isinstance(items, list):
        return out
    for p in items:
        if not isinstance(p, str) or not p.strip() or len(p) > 1000:
            continue
        norm = os.path.abspath(p.strip())
        key = os.path.normcase(norm)
        if key not in seen:
            seen.add(key)
            out.append(norm)
    return out


class SettingsStore:
    def __init__(self, path: Optional[Path] = None):
        self.path = Path(path) if path else paths.settings_path()
        self.backup = self.path.with_suffix(".json.bak")

    def load(self) -> Tuple[Settings, bool]:
        """Return (settings, migrated_from_1x)."""
        for candidate in (self.path, self.backup):
            if candidate.exists():
                try:
                    data = json.loads(candidate.read_text(encoding="utf-8"))
                    if isinstance(data, dict):
                        if candidate is self.backup:
                            logger.warning("Settings restored from backup copy")
                        return Settings.from_dict(data), False
                except Exception as exc:
                    logger.warning("Settings file %s unreadable (%s)", candidate, exc)
        legacy = self.path.parent / "config.json"
        if legacy.exists():
            try:
                old = json.loads(legacy.read_text(encoding="utf-8"))
                s = Settings.from_dict(
                    {
                        "folders": old.get("watched_folders", []),
                        "tolerance_pct": old.get("contradiction_tolerance_pct", 1.0),
                        "auto_watch": old.get("enable_auto_watch", True),
                        "onboarding_done": bool(old.get("watched_folders")),
                    }
                )
                self.save(s)
                logger.info("Imported settings from version 1.x")
                return s, True
            except Exception as exc:
                logger.warning("Could not import 1.x settings: %s", exc)
        return Settings().validate(), False

    def save(self, settings: Settings) -> bool:
        settings.validate()
        data = json.dumps(asdict(settings), indent=2, ensure_ascii=False)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        try:
            fd, tmp = tempfile.mkstemp(prefix="settings-", suffix=".tmp", dir=str(self.path.parent))
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            if self.path.exists():
                try:
                    os.replace(self.path, self.backup)
                except OSError:
                    pass
            os.replace(tmp, self.path)
            return True
        except OSError:
            logger.exception("Could not save settings")
            try:
                os.unlink(tmp)  # type: ignore[possibly-undefined]
            except Exception:
                pass
            return False
