"""Verify every Store / manifest asset and write the asset inventory.

Checks: file opens as an image, real dimensions match the expected ones, PNG format, size under 50 MB,
no transparency where Partner Center needs opaque art, and every logo the manifest references exists
(plain + scale-100/125/150/200/400). Writes StoreAssets/ASSET_INVENTORY.md and .csv.
Exit code 1 when anything fails.
"""
from __future__ import annotations

import csv
import os
import re
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtGui import QGuiApplication, QImage, QImageReader  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
SA = ROOT.parent / "StoreAssets"
app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])


def purpose(rel: str):
    """(purpose, store requirement, must be opaque)"""
    n = rel.replace("\\", "/")
    if n.startswith("Screenshots/"):
        return ("Store screenshot (running application)", "Required: at least 1 desktop screenshot (1366x768 to 3840x2160)", True)
    if "BoxArt_1x1" in n:
        return ("1:1 Box art", "Required Store logo (1080x1080 or 2160x2160)", True)
    if "PosterArt_2x3" in n:
        return ("2:3 Poster art", "Recommended Store logo (720x1080 or 1440x2160)", True)
    if "SuperHeroArt" in n:
        return ("16:9 Super hero art (no text)", "Optional, recommended for featuring (1920x1080 or 3840x2160)", True)
    if "StoreAppTileIcon" in n:
        return ("1:1 App tile icon", "Store logo slot (300x300)", False)
    if n.startswith("Promotional/Feature_"):
        return ("Feature graphic (marketing, with real screenshot)", "Not a Partner Center slot - website / social / trailer stills", True)
    if n.startswith("Promotional/SocialBanner"):
        return ("Social media banner", "Not a Partner Center slot", True)
    if n.startswith("ManifestAssets/"):
        return ("Package logo referenced by AppxManifest", "Required inside the MSIX", False)
    if n.startswith("Logos/"):
        return ("Brand logo", "Brand use (website, documents)", False)
    if n.startswith("Icons/"):
        return ("App icon", "Executable / brand icon", False)
    return ("Other", "", False)


def expected_size(rel: str):
    name = Path(rel).name
    sizes = re.findall(r"(\d{2,})x(\d{2,})", name)  # last "WxH" in the name (ratios like 1x1 are ignored)
    m = sizes[-1] if sizes else None
    if "targetsize-" in name:
        t = int(re.search(r"targetsize-(\d+)", name).group(1))
        return t, t
    base = {"Square44x44Logo": (44, 44), "Square71x71Logo": (71, 71), "Square150x150Logo": (150, 150),
            "Wide310x150Logo": (310, 150), "Square310x310Logo": (310, 310), "StoreLogo": (50, 50),
            "SplashScreen": (620, 300)}
    for k, (w, h) in base.items():
        if name.startswith(k + "."):
            sm = re.search(r"scale-(\d+)", name)
            f = int(sm.group(1)) / 100 if sm else 1.0
            return round(w * f), round(h * f)

    if "_1024" in name:
        return 1024, 1024
    if m:
        return int(m[0]), int(m[1])
    return None


def main() -> int:
    rows = []
    problems = []
    for f in sorted(SA.rglob("*")):
        if not f.is_file() or f.suffix.lower() not in (".png", ".ico"):
            continue
        rel = f.relative_to(SA).as_posix()
        reader = QImageReader(str(f))
        fmt = bytes(reader.format()).decode() or f.suffix.lstrip(".")
        img = QImage(str(f))
        ok = not img.isNull()
        w, h = (img.width(), img.height()) if ok else (0, 0)
        p, req, opaque = purpose(rel)
        notes = []
        if rel.startswith("Screenshots/") and (fmt.lower() != "png" or w < 1366 or h < 768):
            notes.append("desktop listing requires PNG at 1366x768 or larger")
        if not ok:
            notes.append("cannot be opened")
        exp = expected_size(rel) if f.suffix.lower() == ".png" else None
        if exp and (w, h) != exp:
            notes.append(f"expected {exp[0]}x{exp[1]}")
        if f.stat().st_size > 50 * 1024 * 1024:
            notes.append("larger than 50 MB")
        if opaque and ok and img.hasAlphaChannel():
            notes.append("has transparency")
        ready = "Yes" if not notes else "No: " + "; ".join(notes)
        if notes:
            problems.append(f"{rel}: {', '.join(notes)}")
        rows.append((rel, f"{w}x{h}", fmt.upper(), f"{f.stat().st_size / 1024:,.0f} KB", p, req, ready))

    manifest = (ROOT / "packaging" / "AppxManifest.template.xml").read_text(encoding="utf-8")
    for ref in sorted(set(re.findall(r'Assets\\([A-Za-z0-9]+)\.png', manifest))):
        needed = [f"{ref}.png"] + [f"{ref}.scale-{s}.png" for s in (100, 125, 150, 200, 400)]
        for n in needed:
            if not (SA / "ManifestAssets" / n).exists():
                problems.append(f"ManifestAssets/{n} referenced by the manifest is missing")

    shots = {lang: sorted((SA / "Screenshots" / lang).glob("*.png")) for lang in ("English", "Arabic")}
    for lang, files in shots.items():
        if not 1 <= len(files) <= 10:
            problems.append(f"{lang}: {len(files)} screenshots (Partner Center allows 1-10)")

    with open(SA / "ASSET_INVENTORY.csv", "w", newline="", encoding="utf-8-sig") as fh:
        wtr = csv.writer(fh)
        wtr.writerow(["File", "Dimensions", "Format", "Size", "Purpose", "Store requirement", "Ready for submission"])
        wtr.writerows(rows)
    lines = [
        "# NexusGraph Pro — Store asset inventory",
        "",
        f"{len(rows)} files verified by `Source/tools/verify_assets.py` (opens each image and checks its real size, format,",
        "file size and transparency). Manifest assets are additionally checked against `AppxManifest.template.xml`.",
        "",
        f"**Result:** {'all checks passed' if not problems else str(len(problems)) + ' problem(s)'}",
        "",
        "| File | Dimensions | Format | Size | Purpose | Store requirement | Ready |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        if r[0].startswith("ManifestAssets/") and (".scale-" in r[0] or ".targetsize-" in r[0]):
            continue
        lines.append("| " + " | ".join(r) + " |")
    scaled = [r for r in rows if r[0].startswith("ManifestAssets/") and (".scale-" in r[0] or ".targetsize-" in r[0])]
    lines += ["", f"Plus {len(scaled)} scale- and target-size variants in `ManifestAssets/` "
              f"(scale-100/125/150/200/400 for every logo; target sizes 16–256 px with unplated and light-unplated forms "
              f"for the taskbar/Start icon). Every variant is listed in `ASSET_INVENTORY.csv`; all are "
              f"{'ready' if all(r[6] == 'Yes' for r in scaled) else 'NOT all ready'}."]
    if problems:
        lines += ["", "## Problems", ""] + [f"- {p}" for p in problems]
    (SA / "ASSET_INVENTORY.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{len(rows)} files checked, {len(problems)} problem(s)")
    for p in problems:
        print("  -", p)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
