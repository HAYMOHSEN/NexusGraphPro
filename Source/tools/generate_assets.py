"""Generate every logo, manifest asset and promotional graphic for NexusGraph Pro.

Run from the Source folder (after tools/make_screenshots.py for both languages):
    python tools/generate_assets.py
Writes into ../StoreAssets/* and assets/NexusGraphPro.ico. Rendering uses Qt (QPainter), so the
artwork is vector-drawn at every size; fonts: Segoe UI on Windows, Inter + Noto Sans Arabic elsewhere.
"""
from __future__ import annotations

import math
import os
import random
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parents[1]
FINAL = ROOT.parent
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtCore import QPointF, QRectF, Qt  # noqa: E402
from PySide6.QtGui import (  # noqa: E402
    QColor, QFont, QFontMetricsF, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
    QRadialGradient, QTextOption,
)

app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])

from nexusgraph.ui.brand import AMBER, INK_BOTTOM, TEAL, draw_logo  # noqa: E402

SA = FINAL / "StoreAssets"
MANIFEST = SA / "ManifestAssets"
ICONS = SA / "Icons"
LOGOS = SA / "Logos"
PROMO = SA / "Promotional"
SHOTS = SA / "Screenshots"
for d in (MANIFEST, ICONS, LOGOS, PROMO, ROOT / "assets"):
    d.mkdir(parents=True, exist_ok=True)

LATIN = ["Segoe UI Variable Display", "Segoe UI", "Inter Display", "Inter", "Noto Sans Arabic"]
ARABIC = ["Segoe UI", "Noto Sans Arabic", "Inter"]


def font(px: float, weight=QFont.Normal, arabic: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(ARABIC if arabic else LATIN)
    f.setPixelSize(int(px))
    f.setWeight(weight)
    return f


def new_image(w: int, h: int, transparent: bool = True) -> QImage:
    img = QImage(w, h, QImage.Format_ARGB32_Premultiplied)
    img.fill(Qt.transparent if transparent else QColor(INK_BOTTOM))
    return img


def save(img: QImage, path: Path, opaque: bool = False) -> None:
    if opaque:
        img = img.convertToFormat(QImage.Format_RGB32)
    else:
        img = img.convertToFormat(QImage.Format_ARGB32)
    path.parent.mkdir(parents=True, exist_ok=True)
    assert img.save(str(path), "PNG"), path


def painter(img: QImage) -> QPainter:
    p = QPainter(img)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing | QPainter.SmoothPixmapTransform)
    return p


# ----------------------------------------------------------------------------- backgrounds
def ink_background(p: QPainter, w: int, h: int, seed: int = 3, network: bool = True) -> None:
    g = QLinearGradient(0, 0, w, h)
    g.setColorAt(0.0, QColor("#0B2530"))
    g.setColorAt(0.55, QColor(INK_BOTTOM))
    g.setColorAt(1.0, QColor("#07131A"))
    p.fillRect(0, 0, w, h, g)
    glow = QRadialGradient(QPointF(w * 0.78, h * 0.30), max(w, h) * 0.55)
    glow.setColorAt(0.0, QColor(45, 212, 191, 55))
    glow.setColorAt(1.0, QColor(45, 212, 191, 0))
    p.fillRect(0, 0, w, h, glow)
    if network:
        draw_network(p, QRectF(0, 0, w, h), seed=seed, alpha=30)


def draw_network(p: QPainter, area: QRectF, seed: int = 3, alpha: int = 70, nodes: int = 46) -> None:
    rnd = random.Random(seed)
    pts = [QPointF(area.x() + rnd.random() * area.width(), area.y() + rnd.random() * area.height()) for _ in range(nodes)]
    s = min(area.width(), area.height())
    pen = QPen(QColor(45, 212, 191, alpha), max(1.0, s * 0.0016))
    p.setPen(pen)
    for i, a in enumerate(pts):
        dists = sorted(((math.hypot(a.x() - b.x(), a.y() - b.y()), j) for j, b in enumerate(pts) if j != i))[:2]
        for _d, j in dists:
            p.drawLine(a, pts[j])
    p.setPen(Qt.NoPen)
    for i, a in enumerate(pts):
        r = s * (0.004 + rnd.random() * 0.005)
        c = QColor(AMBER if i % 9 == 0 else "#E6FFFA")
        c.setAlpha(min(255, alpha * 3) if i % 9 == 0 else alpha + 40)
        p.setBrush(c)
        p.drawEllipse(a, r, r)


def radar_rings(p: QPainter, center: QPointF, radius: float, alpha: int = 60) -> None:
    for k in range(1, 5):
        pen = QPen(QColor(45, 212, 191, max(10, alpha - k * 10)), radius * 0.006)
        p.setPen(pen)
        p.setBrush(Qt.NoBrush)
        r = radius * k / 4
        p.drawEllipse(center, r, r)
    sweep = QPainterPath()
    sweep.moveTo(center)
    sweep.arcTo(QRectF(center.x() - radius, center.y() - radius, 2 * radius, 2 * radius), 20, 38)
    sweep.closeSubpath()
    g = QRadialGradient(center, radius)
    g.setColorAt(0.0, QColor(45, 212, 191, 90))
    g.setColorAt(1.0, QColor(45, 212, 191, 0))
    p.fillPath(sweep, g)


# ----------------------------------------------------------------------------- logos
def logo_image(w: int, h: int, scale: float = 1.0, tile: bool = True, on_dark: bool = True) -> QImage:
    img = new_image(w, h)
    p = painter(img)
    s = min(w, h) * scale
    draw_logo(p, QRectF((w - s) / 2, (h - s) / 2, s, s), tile=tile, on_dark=on_dark)
    p.end()
    return img


SCALES = {100: 1.0, 125: 1.25, 150: 1.5, 200: 2.0, 400: 4.0}
MANIFEST_SPECS = {
    # name: (base width, base height, logo scale relative to the shorter side)
    "Square44x44Logo": (44, 44, 1.0),
    "Square71x71Logo": (71, 71, 0.66),
    "Square150x150Logo": (150, 150, 0.56),
    "Wide310x150Logo": (310, 150, 0.56),
    "Square310x310Logo": (310, 310, 0.52),
    "StoreLogo": (50, 50, 1.0),
    "SplashScreen": (620, 300, 0.56),
}
TARGET_SIZES = (16, 20, 24, 30, 32, 36, 40, 48, 60, 64, 72, 80, 96, 256)


def make_manifest_assets() -> None:
    for f in MANIFEST.glob("*.png"):
        f.unlink()
    for name, (bw, bh, sc) in MANIFEST_SPECS.items():
        save(logo_image(bw, bh, sc), MANIFEST / f"{name}.png")
        for scale, k in SCALES.items():
            save(logo_image(round(bw * k), round(bh * k), sc), MANIFEST / f"{name}.scale-{scale}.png")
    for t in TARGET_SIZES:
        img = logo_image(t, t, 1.0)
        save(img, MANIFEST / f"Square44x44Logo.targetsize-{t}.png")
        save(img, MANIFEST / f"Square44x44Logo.targetsize-{t}_altform-unplated.png")
        save(img, MANIFEST / f"Square44x44Logo.targetsize-{t}_altform-lightunplated.png")


def make_icons() -> None:
    from PIL import Image

    sizes = (16, 20, 24, 32, 40, 48, 64, 128, 256)
    pngs = []
    for s in sizes:
        path = ICONS / f"AppIcon_{s}x{s}.png"
        save(logo_image(s, s, 1.0), path)
        pngs.append(path)
    save(logo_image(300, 300, 1.0), ICONS / "StoreAppTileIcon_300x300.png")
    base = Image.open(ICONS / "AppIcon_256x256.png")
    imgs = [Image.open(p) for p in pngs]
    for target in (ROOT / "assets" / "NexusGraphPro.ico", ICONS / "NexusGraphPro.ico"):
        base.save(target, format="ICO", sizes=[(s, s) for s in sizes], append_images=imgs)
    save(logo_image(256, 256, 1.0), ROOT / "assets" / "AppIcon_256.png")


def wordmark(p: QPainter, x: float, y: float, height: float, on_dark: bool, align_right: bool = False) -> float:
    """Draw 'NexusGraph PRO'; returns the drawn width."""
    name_f = font(height * 0.62, QFont.Bold)
    pro_f = font(height * 0.30, QFont.Black)
    fm = QFontMetricsF(name_f)
    fm2 = QFontMetricsF(pro_f)
    name_w = fm.horizontalAdvance("NexusGraph")
    pro_w = fm2.horizontalAdvance("PRO") + height * 0.30
    total = name_w + height * 0.18 + pro_w
    x0 = x - total if align_right else x
    p.setFont(name_f)
    p.setPen(QColor("#F2FBFA" if on_dark else "#10232B"))
    base = y + height * 0.70
    p.drawText(QPointF(x0, base), "NexusGraph")
    px = x0 + name_w + height * 0.18
    pill = QRectF(px, base - fm2.ascent() - height * 0.08, pro_w, fm2.height() + height * 0.08)
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(TEAL if on_dark else "#0F766E"))
    p.drawRoundedRect(pill, pill.height() / 2, pill.height() / 2)
    p.setFont(pro_f)
    p.setPen(QColor(INK_BOTTOM if on_dark else "#FFFFFF"))
    p.drawText(pill, Qt.AlignCenter, "PRO")
    return total


def make_logos() -> None:
    save(logo_image(1024, 1024, 1.0), LOGOS / "Logo_Tile_1024.png")
    save(logo_image(1024, 1024, 0.9, tile=False, on_dark=False), LOGOS / "Logo_Mark_OnLight_1024.png")
    save(logo_image(1024, 1024, 0.9, tile=False, on_dark=True), LOGOS / "Logo_Mark_OnDark_1024.png")
    for on_dark in (False, True):
        img = new_image(2400, 720)
        p = painter(img)
        draw_logo(p, QRectF(60, 90, 540, 540))
        wordmark(p, 680, 210, 300, on_dark)
        p.end()
        save(img, LOGOS / f"Logo_Horizontal_{'OnDark' if on_dark else 'OnLight'}_2400x720.png")
    for size in (2160, 1080):
        img = new_image(size, size, transparent=False)
        p = painter(img)
        ink_background(p, size, size, seed=11)
        radar_rings(p, QPointF(size * 0.5, size * 0.43), size * 0.42, alpha=50)
        draw_logo(p, QRectF(size * 0.29, size * 0.17, size * 0.42, size * 0.42))
        f = font(size * 0.085, QFont.Bold)
        p.setFont(f)
        p.setPen(QColor("#F2FBFA"))
        p.drawText(QRectF(0, size * 0.66, size, size * 0.12), Qt.AlignCenter, "NexusGraph Pro")
        p.setFont(font(size * 0.036))
        p.setPen(QColor("#9FE7DC"))
        p.drawText(QRectF(0, size * 0.78, size, size * 0.06), Qt.AlignCenter, "Knowledge map · Search · Contradiction radar")
        p.end()
        save(img, LOGOS / f"BoxArt_1x1_{size}x{size}.png", opaque=True)


# ----------------------------------------------------------------------------- promotional
COPY = {
    "en": {
        "tagline": "Your documents, cross-checked.",
        "sub": "Search every file, map how they connect, and catch figures that contradict each other — offline, on your PC.",
        "features": [
            ("01_radar_conflicts.png", "Catch contradicting figures before you hit send",
             "Every number in a draft is checked against your own documents, with units understood."),
            ("02_search.png", "Find any passage in seconds",
             "Arabic and English search with exact page, slide and cell citations."),
            ("03_metrics_evolution.png", "See how your numbers drifted",
             "Every repeated figure, grouped by topic and traced across files."),
            ("04_knowledge_map.png", "See how your documents connect",
             "An interactive map of the topics your files share."),
        ],
        "bullets": ["Works offline", "No account", "Arabic & English"],
    },
    "ar": {
        "tagline": "مستنداتك، مُراجَعة بعضها ببعض.",
        "sub": "ابحث في كل ملف، وشاهد كيف ترتبط ملفاتك، واكتشف الأرقام المتناقضة — دون إنترنت وعلى جهازك.",
        "features": [
            ("01_radar_conflicts.png", "اكتشف الأرقام المتناقضة قبل الإرسال",
             "يُقارَن كل رقم في مسودتك بمستنداتك أنت، مع فهم الوحدات."),
            ("02_search.png", "اعثر على أي فقرة في ثوانٍ",
             "بحث عربي وإنجليزي مع الإشارة الدقيقة إلى الصفحة والشريحة والخلية."),
            ("03_metrics_evolution.png", "تتبّع كيف تغيّرت أرقامك",
             "كل رقم متكرر مجمّع حسب الموضوع ومتتبَّع عبر الملفات."),
            ("04_knowledge_map.png", "شاهد كيف ترتبط مستنداتك",
             "خريطة تفاعلية للمواضيع المشتركة بين ملفاتك."),
        ],
        "bullets": ["يعمل دون إنترنت", "بلا حساب", "عربي وإنجليزي"],
    },
}


def draw_text_block(p: QPainter, rect: QRectF, text: str, f: QFont, color: str, rtl: bool, align=None) -> float:
    opt = QTextOption()
    opt.setWrapMode(QTextOption.WordWrap)
    opt.setTextDirection(Qt.RightToLeft if rtl else Qt.LeftToRight)
    opt.setAlignment(align if align is not None else ((Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignTop))
    p.setFont(f)
    p.setPen(QColor(color))
    p.drawText(rect, text, opt)
    br = p.boundingRect(rect, text, opt)
    return br.height()


def framed_screenshot(p: QPainter, shot: QImage, rect: QRectF, radius: float) -> None:
    shadow = QRectF(rect).adjusted(-6, 10, 6, 26)
    for i in range(14):
        c = QColor(0, 0, 0, 10)
        p.setPen(Qt.NoPen)
        p.setBrush(c)
        p.drawRoundedRect(shadow.adjusted(i, i, -i, -i), radius + 10 - i * 0.5, radius + 10 - i * 0.5)
    clip = QPainterPath()
    clip.addRoundedRect(rect, radius, radius)
    p.save()
    p.setClipPath(clip)
    p.drawImage(rect, shot)
    p.restore()
    p.setPen(QPen(QColor(255, 255, 255, 40), 2))
    p.setBrush(Qt.NoBrush)
    p.drawRoundedRect(rect, radius, radius)


def make_features() -> None:
    for lang, copy in COPY.items():
        rtl = lang == "ar"
        folder = SHOTS / ("Arabic" if rtl else "English")
        for idx, (shot_name, head, sub) in enumerate(copy["features"], 1):
            w, h = 1920, 1080
            img = new_image(w, h, transparent=False)
            p = painter(img)
            ink_background(p, w, h, seed=20 + idx)
            veil = QLinearGradient(0, 0, w, 0)
            dark = QColor(7, 19, 26, 210)
            clear = QColor(7, 19, 26, 0)
            veil.setColorAt(0.0, clear if rtl else dark)
            veil.setColorAt(0.42, clear if rtl else QColor(7, 19, 26, 120))
            veil.setColorAt(0.58, QColor(7, 19, 26, 120) if rtl else clear)
            veil.setColorAt(1.0, dark if rtl else clear)
            p.fillRect(0, 0, w, h, veil)
            shot = QImage(str(folder / shot_name))
            sw = 1180
            sh = sw * shot.height() / shot.width()
            sx = 60 if rtl else w - sw - 60
            framed_screenshot(p, shot, QRectF(sx, (h - sh) / 2 + 40, sw, sh), 18)
            col_x = sw + 120 if rtl else 70
            col_w = w - sw - 190
            # brand row
            mark = QRectF(col_x + col_w - 72 if rtl else col_x, 90, 72, 72)
            draw_logo(p, mark)
            p.setFont(font(34, QFont.Bold))
            p.setPen(QColor("#F2FBFA"))
            name_rect = QRectF(col_x, 90, col_w - 90, 72)
            if rtl:
                p.drawText(name_rect, Qt.AlignRight | Qt.AlignVCenter, "NexusGraph Pro")
            else:
                p.drawText(name_rect.translated(90, 0), Qt.AlignLeft | Qt.AlignVCenter, "NexusGraph Pro")
            y = 260
            y += draw_text_block(p, QRectF(col_x, y, col_w, 420), head, font(64, QFont.Bold, rtl), "#FFFFFF", rtl) + 28
            draw_text_block(p, QRectF(col_x, y, col_w, 300), sub, font(31, QFont.Normal, rtl), "#A9E9DF", rtl)
            yb = 860
            for b in copy["bullets"]:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(TEAL))
                cx = col_x + col_w - 10 if rtl else col_x + 10
                p.drawEllipse(QPointF(cx, yb + 20), 8, 8)
                tr = QRectF(col_x, yb, col_w - 34, 40) if rtl else QRectF(col_x + 34, yb, col_w - 34, 40)
                p.setFont(font(28, QFont.DemiBold, rtl))
                p.setPen(QColor("#E6FFFA"))
                p.drawText(tr, (Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignVCenter, b)
                yb += 52
            p.end()
            save(img, PROMO / f"Feature_{idx:02d}_{lang.upper()}_1920x1080.png", opaque=True)


def make_posters() -> None:
    for lang, copy in COPY.items():
        rtl = lang == "ar"
        for (w, h) in ((1440, 2160), (720, 1080)):
            k = w / 1440
            img = new_image(w, h, transparent=False)
            p = painter(img)
            ink_background(p, w, h, seed=5)
            radar_rings(p, QPointF(w * 0.5, h * 0.30), w * 0.55, alpha=55)
            draw_logo(p, QRectF(w * 0.27, h * 0.12, w * 0.46, w * 0.46))
            p.setFont(font(120 * k, QFont.Bold))
            p.setPen(QColor("#F7FFFE"))
            p.drawText(QRectF(0, h * 0.47, w, 170 * k), Qt.AlignCenter, "NexusGraph Pro")
            draw_text_block(p, QRectF(110 * k, h * 0.56, w - 220 * k, 160 * k), copy["tagline"],
                            font(64 * k, QFont.DemiBold, rtl), "#7FE3D4", rtl, Qt.AlignHCenter | Qt.AlignTop)
            draw_text_block(p, QRectF(150 * k, h * 0.64, w - 300 * k, 300 * k), copy["sub"],
                            font(44 * k, QFont.Normal, rtl), "#D7F5F0", rtl, Qt.AlignHCenter | Qt.AlignTop)
            shot = QImage(str(SHOTS / ("Arabic" if rtl else "English") / "01_radar_conflicts.png"))
            sw = w * 0.86
            sh = sw * shot.height() / shot.width()
            framed_screenshot(p, shot, QRectF((w - sw) / 2, h * 0.80, sw, sh), 22 * k)
            p.end()
            save(img, PROMO / f"PosterArt_2x3_{w}x{h}_{lang.upper()}.png", opaque=True)


def make_hero() -> None:
    for (w, h) in ((3840, 2160), (1920, 1080)):
        img = new_image(w, h, transparent=False)
        p = painter(img)
        ink_background(p, w, h, seed=42, network=False)
        draw_network(p, QRectF(0, 0, w, h), seed=42, alpha=70, nodes=80)
        radar_rings(p, QPointF(w * 0.70, h * 0.46), h * 0.42, alpha=75)
        draw_logo(p, QRectF(w * 0.70 - h * 0.17, h * 0.46 - h * 0.17, h * 0.34, h * 0.34))
        p.end()
        save(img, PROMO / f"SuperHeroArt_16x9_{w}x{h}.png", opaque=True)


def make_social() -> None:
    for lang, copy in COPY.items():
        rtl = lang == "ar"
        w, h = 1200, 630
        img = new_image(w, h, transparent=False)
        p = painter(img)
        ink_background(p, w, h, seed=9)
        shot = QImage(str(SHOTS / ("Arabic" if rtl else "English") / "01_radar_conflicts.png"))
        sw = 640
        sh = sw * shot.height() / shot.width()
        framed_screenshot(p, shot, QRectF(30 if rtl else w - sw - 30, (h - sh) / 2, sw, sh), 12)
        col_x = sw + 60 if rtl else 40
        col_w = w - sw - 100
        draw_logo(p, QRectF(col_x + col_w - 64 if rtl else col_x, 60, 64, 64))
        p.setFont(font(30, QFont.Bold))
        p.setPen(QColor("#F2FBFA"))
        p.drawText(QRectF(col_x, 140, col_w, 44), (Qt.AlignRight if rtl else Qt.AlignLeft) | Qt.AlignVCenter, "NexusGraph Pro")
        draw_text_block(p, QRectF(col_x, 200, col_w, 200), copy["features"][0][1], font(38, QFont.Bold, rtl), "#FFFFFF", rtl)
        draw_text_block(p, QRectF(col_x, 420, col_w, 140), copy["tagline"], font(22, QFont.Normal, rtl), "#A9E9DF", rtl)
        p.end()
        save(img, PROMO / f"SocialBanner_{lang.upper()}_1200x630.png", opaque=True)


def main() -> None:
    make_manifest_assets()
    make_icons()
    make_logos()
    make_features()
    make_posters()
    make_hero()
    make_social()
    n = sum(1 for _ in SA.rglob("*.png"))
    print(f"Generated assets: {n} PNG files under {SA}")


if __name__ == "__main__":
    main()
