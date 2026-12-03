"""Single source of truth for the Microsoft Store listing (English + Arabic).

Run from the Source folder:  python tools/listing_content.py
Writes ../StoreListing/{en-US,ar-SA}/NN_*.txt, Listing_*.md, a .docx of the whole listing, the privacy
policy and support pages, and checks every Partner Center length limit (exit code 1 on a violation).
The text deliberately names no third-party brands (an earlier Jotech submission was blocked for that).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT.parent / "StoreListing"

PRIVACY_URL = "https://haymohsen.github.io/NexusGraphPro/privacy"
SUPPORT_URL = "https://haymohsen.github.io/NexusGraphPro/support"
EMAIL = "haymohsen@gmail.com"

EN = {
    "01_ProductName": "NexusGraph Pro",
    "02_ShortTitle": "NexusGraph Pro",
    "03_ShortDescription": (
        "Search your documents offline, see how they connect, and catch figures that contradict each other "
        "before you send a draft. Works in English and Arabic."
    ),
    "04_Description": """NexusGraph Pro turns the folders you already work in into a private, searchable knowledge base, and then checks your numbers for you.

Point it at a project folder and it reads your PDF, DOCX, XLSX, PPTX, Markdown, TXT and CSV files, remembering exactly where every passage and every figure came from: the page, the paragraph, the slide or the spreadsheet row. Search in Arabic or English and get ranked results with the matching words highlighted and a citation you can copy straight into a report.

The Contradiction Radar is what makes it different. Before you send a proposal, an investor update or a thesis chapter, drop the draft on the Radar. Every figure in it, from budgets and percentages to capacities, quantities and dates, is compared with what your other documents say. NexusGraph Pro understands units and scales, so 5 MW and 5,000 kW agree while USD 10.4 million and USD 9.6 million do not. Each disagreement is shown side by side with both sources, how far apart the values are, and a one-click way to open the original file. You can also paste the text of an email or a message and check it the same way, and export the findings as an HTML, Markdown or CSV report.

The Metrics view finds every figure your library states more than once, shows which ones have drifted between files, and lists them oldest first so you can follow how a value evolved. The Knowledge Map draws your documents and the topics they share as an interactive network that you can drag, zoom and explore.

Everything happens on your PC. There is no account, nothing is uploaded, no internet connection is needed, and your files are never modified. New and edited files in watched folders are picked up a few seconds after you save them, and a live alert tells you when a change introduces a figure that disagrees with the rest of your library.

The app comes with an English and an Arabic interface with full right-to-left layout, light and dark themes, keyboard shortcuts, and a sample library so you can try every feature in a minute.

Good to know: PDF files need selectable text, so scanned pages without a text layer are listed as needing attention. Older .doc, .xls and .ppt files are not read; save them in the newer formats first. Search matches words and their forms rather than meanings, and every flagged figure links to its source so you can confirm it.""",
    "05_ProductFeatures": [
        "Contradiction Radar: compare every figure in a draft with your own documents before you send it",
        "Unit-aware comparison: MW and kW, thousand, million and billion, percentages and Arabic-Indic digits",
        "Side-by-side evidence with the file and the page, paragraph, slide or spreadsheet row of both values",
        "Export radar findings as HTML, Markdown or CSV reports",
        "Paste text from an email or a message and check its figures instantly",
        "Live alerts when an edited file starts to disagree with the rest of your library",
        "Metrics view: every repeated figure, how much it varies and how it changed over time",
        "Ranked search in Arabic and English with highlighted matches and copyable citations",
        "Arabic-aware matching with or without diacritics, hamza forms and attached prefixes",
        "Exact-phrase search, partial-word matching and file-type filters",
        "Interactive Knowledge Map of documents and the topics they share, with PNG export",
        "Reads PDF, DOCX, XLSX, PPTX, Markdown, TXT and CSV files",
        "Watches your folders and indexes new or edited files automatically",
        "Library view that explains every file it could not read: password, damage, scan or size",
        "Identical copies of a file are detected and shown once in search results",
        "Fully offline: no account, no upload, no internet connection needed",
        "Your documents are never modified, and removing a folder never deletes files",
        "English and Arabic interface with right-to-left layout, light and dark themes",
        "Keyboard shortcuts, drag and drop, and a notification-area mode that keeps your library current",
        "Sample library in English and Arabic to try every feature in a minute",
    ],
    "06_WhatsNew": (
        "Version 2.0 is a complete rebuild: a new Fluent-style interface in English and Arabic, the unit-aware "
        "Contradiction Radar with side-by-side evidence and reports, the Metrics view, a draggable Knowledge Map, "
        "faster ranked search, live folder updates with alerts, and a safer reader that isolates damaged files."
    ),
    "07_SearchTerms": [
        "document search", "contradiction checker", "knowledge graph", "offline file search", "Arabic search",
        "fact checker", "report consistency",
    ],
    "08_ScreenshotCaptions": [
        "01 Contradiction Radar: every figure in your draft checked against your library, side by side",
        "02 Ranked Arabic and English search with exact page, slide and cell citations",
        "03 Metrics: see which figures drifted between files and how they evolved",
        "04 Knowledge Map: your documents connected through the topics they share",
        "05 Overview of your library, recent checks and the metrics that disagree",
        "06 Library: watched folders, file status and a clear reason for any file it could not read",
        "07 Start in seconds with your own folder or the built-in sample library",
        "08 Light and dark themes: confirmed figures shown in dark mode",
    ],
    "09_SystemRequirements": (
        "Windows 10 version 1809 or later, or Windows 11, 64-bit (x64). About 400 MB of disk space for the app, "
        "plus space for the local index (typically a fraction of the size of the indexed files). 4 GB of RAM or "
        "more is recommended for large libraries."
    ),
    "10_CopyrightAndTrademark": "© 2026 Jotech. All rights reserved.",
    "11_AdditionalLicenseTerms": (
        "NexusGraph Pro includes open-source components used under their licences: Qt 6 and PySide6 (LGPL-3.0, "
        "dynamically linked; source available from the Qt Project), Python (PSF License), NumPy (BSD-3-Clause), "
        "pypdf (BSD-3-Clause), pypdfium2 and PDFium (Apache-2.0 / BSD-3-Clause), python-docx (MIT), openpyxl (MIT), "
        "python-pptx (MIT), lxml (BSD-3-Clause), Pillow (MIT-CMU), XlsxWriter (BSD-2-Clause), watchdog (Apache-2.0), "
        "defusedxml (PSF License), et-xmlfile (MIT) and typing-extensions (PSF License). The full list is shown in "
        "the app under Help & About."
    ),
    "12_DevelopedBy": "Jotech",
}

AR = {
    "01_ProductName": "NexusGraph Pro",
    "02_ShortTitle": "NexusGraph Pro",
    "03_ShortDescription": (
        "ابحث في مستنداتك دون إنترنت، وشاهد كيف ترتبط ببعضها، واكتشف الأرقام المتناقضة قبل إرسال أي مسودة. "
        "يعمل بالعربية والإنجليزية."
    ),
    "04_Description": """يحوّل NexusGraph Pro المجلدات التي تعمل فيها كل يوم إلى قاعدة معرفة خاصة قابلة للبحث، ثم يراجع أرقامك نيابةً عنك.

اختر مجلد مشروعك، وسيقرأ التطبيق ملفات PDF وDOCX وXLSX وPPTX وMarkdown وTXT وCSV، ويحفظ المصدر الدقيق لكل فقرة ولكل رقم: الصفحة أو الفقرة أو الشريحة أو صف الجدول. ابحث بالعربية أو الإنجليزية لتحصل على نتائج مرتّبة حسب الصلة مع إبراز الكلمات المطابقة وإشارة مرجعية يمكنك نسخها مباشرة إلى تقريرك.

رادار التناقضات هو ما يميّز التطبيق. قبل أن ترسل مقترحاً أو تحديثاً للمستثمرين أو فصلاً من رسالة جامعية، أفلت المسودة على الرادار، فيُقارَن كل رقم فيها، من الميزانيات والنسب إلى القدرات والكميات والتواريخ، بما تقوله مستنداتك الأخرى. يفهم NexusGraph Pro الوحدات والمقادير، فيعدّ 5 ميغاواط و5,000 كيلوواط متطابقين، بينما يُنبّهك إلى الفرق بين 10.4 مليون دولار و9.6 مليون دولار. يُعرض كل اختلاف جنباً إلى جنب مع المصدرين ومقدار الفرق، وتستطيع فتح الملف الأصلي بنقرة واحدة. ويمكنك أيضاً لصق نص رسالة بريد أو محادثة وفحصه بالطريقة نفسها، وتصدير النتائج في تقرير HTML أو Markdown أو CSV.

أما عرض المؤشرات فيجمع كل رقم يتكرر في مكتبتك، ويُظهر الأرقام التي تغيّرت قيمها بين الملفات، ويرتّبها من الأقدم إلى الأحدث لتتابع تطوّر القيمة. وترسم خريطة المعرفة مستنداتك والمواضيع المشتركة بينها في شبكة تفاعلية يمكنك سحبها وتكبيرها واستكشافها.

كل شيء يجري على جهازك: لا حساب، ولا رفع لأي ملف، ولا حاجة إلى الإنترنت، ولا تُعدَّل ملفاتك أبداً. تُضاف الملفات الجديدة والمعدّلة في المجلدات المراقبة بعد ثوانٍ من حفظها، وينبّهك تنبيه مباشر عندما يُدخل تعديلٌ ما رقماً يخالف بقية مكتبتك.

يأتي التطبيق بواجهة عربية وإنجليزية مع اتجاه كامل من اليمين إلى اليسار، وسمتين فاتحة وداكنة، واختصارات للوحة المفاتيح، ومكتبة نموذجية لتجرّب كل الميزات خلال دقيقة.

ملاحظات: يجب أن تحتوي ملفات PDF على نص قابل للتحديد، أما الصفحات الممسوحة ضوئياً دون طبقة نصية فتظهر ضمن الملفات التي تحتاج انتباهاً. لا تُقرأ ملفات .doc و.xls و.ppt القديمة، فاحفظها بالصيغ الأحدث أولاً. يطابق البحث الكلمات وصيغها لا المعاني، وكل رقم يُنبَّه عليه مرتبط بمصدره لتتحقق منه بنفسك.""",
    "05_ProductFeatures": [
        "رادار التناقضات: قارن كل رقم في المسودة بمستنداتك قبل إرسالها",
        "مقارنة تفهم الوحدات: ميغاواط وكيلوواط، والألف والمليون والمليار، والنسب المئوية والأرقام العربية",
        "عرض الدليل جنباً إلى جنب مع اسم الملف والصفحة أو الفقرة أو الشريحة أو صف الجدول لكلتا القيمتين",
        "تصدير نتائج الرادار في تقارير HTML أو Markdown أو CSV",
        "الصق نص رسالة بريد أو محادثة وافحص أرقامه فوراً",
        "تنبيهات مباشرة عندما يبدأ ملف معدَّل بمخالفة بقية مكتبتك",
        "عرض المؤشرات: كل رقم متكرر ومقدار تفاوته وكيف تغيّر مع الوقت",
        "بحث مرتّب حسب الصلة بالعربية والإنجليزية مع إبراز المطابقات وإشارات مرجعية قابلة للنسخ",
        "مطابقة عربية ذكية مع التشكيل ودونه واختلاف الهمزات والسوابق المتصلة",
        "بحث بالعبارة المطابقة ومطابقة الكلمات غير المكتملة وتصفية حسب نوع الملف",
        "خريطة معرفة تفاعلية للمستندات والمواضيع المشتركة مع التصدير بصيغة PNG",
        "يقرأ ملفات PDF وDOCX وXLSX وPPTX وMarkdown وTXT وCSV",
        "يراقب مجلداتك ويفهرس الملفات الجديدة والمعدّلة تلقائياً",
        "عرض للمكتبة يشرح سبب تعذّر قراءة أي ملف: كلمة مرور أو تلف أو مسح ضوئي أو حجم",
        "اكتشاف النسخ المتطابقة من الملفات وعرضها مرة واحدة في نتائج البحث",
        "يعمل دون إنترنت بالكامل: لا حساب ولا رفع للملفات",
        "لا تُعدَّل مستنداتك أبداً، وإزالة مجلد من المكتبة لا تحذف أي ملف",
        "واجهة عربية وإنجليزية باتجاه من اليمين إلى اليسار وسمتين فاتحة وداكنة",
        "اختصارات لوحة المفاتيح والسحب والإفلات ووضع منطقة الإشعارات لإبقاء مكتبتك محدّثة",
        "مكتبة نموذجية بالعربية والإنجليزية لتجربة كل الميزات خلال دقيقة",
    ],
    "06_WhatsNew": (
        "الإصدار 2.0 إعادة بناء كاملة: واجهة جديدة بالعربية والإنجليزية، ورادار تناقضات يفهم الوحدات مع عرض الأدلة "
        "جنباً إلى جنب وتقارير قابلة للتصدير، وعرض المؤشرات، وخريطة معرفة قابلة للسحب، وبحث أسرع، وتحديث مباشر "
        "للمجلدات مع التنبيهات، وقارئ أكثر أماناً يعزل الملفات التالفة."
    ),
    "07_SearchTerms": [
        "بحث المستندات", "كشف التناقضات", "خريطة المعرفة", "بحث الملفات دون إنترنت", "بحث عربي",
        "تدقيق الأرقام", "مراجعة التقارير",
    ],
    "08_ScreenshotCaptions": [
        "01 رادار التناقضات: كل رقم في مسودتك يُقارن بمكتبتك جنباً إلى جنب",
        "02 بحث عربي وإنجليزي مرتّب حسب الصلة مع الإشارة إلى الصفحة والشريحة والخلية",
        "03 المؤشرات: اعرف الأرقام التي تغيّرت بين الملفات وكيف تطوّرت",
        "04 خريطة المعرفة: مستنداتك مترابطة عبر المواضيع المشتركة",
        "05 نظرة عامة على مكتبتك وآخر الفحوص والمؤشرات المختلفة",
        "06 المكتبة: المجلدات المراقبة وحالة كل ملف وسبب واضح لأي ملف تعذّرت قراءته",
        "07 ابدأ خلال ثوانٍ بمجلدك الخاص أو بالمكتبة النموذجية",
        "08 سمة فاتحة وأخرى داكنة: الأرقام المؤكدة في الوضع الداكن",
    ],
    "09_SystemRequirements": (
        "Windows 10 الإصدار 1809 أو أحدث، أو Windows 11، بنظام 64 بت (x64). نحو 400 ميغابايت من مساحة القرص "
        "للتطبيق، إضافة إلى مساحة للفهرس المحلي (عادةً جزء صغير من حجم الملفات المفهرسة). يُنصح بذاكرة 4 غيغابايت "
        "أو أكثر للمكتبات الكبيرة."
    ),
    "10_CopyrightAndTrademark": "© 2026 Jotech. جميع الحقوق محفوظة.",
    "11_AdditionalLicenseTerms": EN["11_AdditionalLicenseTerms"],
    "12_DevelopedBy": "Jotech",
}

LIMITS = {
    "01_ProductName": 256, "02_ShortTitle": 50, "03_ShortDescription": 1000, "04_Description": 10000,
    "06_WhatsNew": 1500, "09_SystemRequirements": 2000, "10_CopyrightAndTrademark": 200,
    "11_AdditionalLicenseTerms": 10000, "12_DevelopedBy": 255,
}
BANNED = ["android", "iphone", "ipad", "google", "apple", "chatgpt", "openai", "microsoft word", "excel",
          "powerpoint", "dropbox", "onedrive", "notion", "obsidian", "evernote", "free", "مجاني", "best", "#1"]


def check(lang: str, data: dict) -> list:
    errors = []
    for key, limit in LIMITS.items():
        if len(data[key]) > limit:
            errors.append(f"{lang} {key}: {len(data[key])} > {limit} characters")
    feats = data["05_ProductFeatures"]
    if len(feats) > 20:
        errors.append(f"{lang}: more than 20 features")
    for f in feats:
        if len(f) > 200:
            errors.append(f"{lang} feature too long ({len(f)}): {f[:40]}…")
    terms = data["07_SearchTerms"]
    if len(terms) > 7 or sum(len(t.split()) for t in terms) > 21 or any(len(t) > 30 for t in terms):
        errors.append(f"{lang}: search terms exceed 7 terms / 30 characters / 21 words")
    for c in data["08_ScreenshotCaptions"]:
        if len(c) > 200:
            errors.append(f"{lang}: caption over 200 characters")
    if "http" in data["04_Description"].lower() or "\n- " in data["04_Description"] or "•" in data["04_Description"]:
        errors.append(f"{lang}: description must be prose without URLs or bullet lists")
    text = " ".join(str(v) for v in data.values()).lower()
    for word in BANNED:
        if f" {word} " in f" {text} ".replace(",", " ").replace(".", " ") and word != "excel":
            errors.append(f"{lang}: contains '{word}'")
        if word == "excel" and " excel" in text:
            errors.append(f"{lang}: contains 'excel'")
    return errors


def write_lang(code: str, data: dict) -> None:
    d = OUT / code
    d.mkdir(parents=True, exist_ok=True)
    for key, value in data.items():
        text = "\n".join(value) if isinstance(value, list) else value
        (d / f"{key}.txt").write_text(text + "\n", encoding="utf-8")
    rtl = code.startswith("ar")
    md = [f"# NexusGraph Pro — Store listing ({code})", ""]
    if rtl:
        md += ["<div dir=\"rtl\">", ""]
    titles = {
        "01_ProductName": "Product name", "02_ShortTitle": "Short title", "03_ShortDescription": "Short description",
        "04_Description": "Description (prose only)", "05_ProductFeatures": "Product features (one per box)",
        "06_WhatsNew": "What's new in this version (leave empty for the first submission)",
        "07_SearchTerms": "Search terms (7 max)", "08_ScreenshotCaptions": "Screenshot captions",
        "09_SystemRequirements": "Additional system requirements", "10_CopyrightAndTrademark": "Copyright and trademark info",
        "11_AdditionalLicenseTerms": "Additional license terms", "12_DevelopedBy": "Developed by",
    }
    for key, value in data.items():
        md.append(f"## {titles[key]}")
        md.append("")
        if isinstance(value, list):
            md += [f"{i}. {v}" for i, v in enumerate(value, 1)]
        else:
            md.append(value)
        md.append("")
    if rtl:
        md.append("</div>")
    (OUT / f"Listing_{code}.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def write_docx() -> None:
    import docx
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.shared import Pt

    d = docx.Document()
    d.styles["Normal"].font.name = "Segoe UI"
    d.styles["Normal"].font.size = Pt(10.5)
    d.add_heading("NexusGraph Pro — Microsoft Store listing", 0)
    d.add_paragraph("Editable copy of every listing field in English and Arabic. The numbered .txt files in "
                    "StoreListing/en-US and StoreListing/ar-SA hold the same text for copy and paste.")
    for code, data in (("English (United States) — en-US", EN), ("Arabic (Saudi Arabia) — ar-SA", AR)):
        d.add_heading(code, 1)
        rtl = "ar-SA" in code
        for key, value in data.items():
            d.add_heading(key[3:].replace("And", " and ").replace("Product", "Product ").strip(), 2)
            items = value if isinstance(value, list) else value.split("\n\n")
            for item in items:
                p = d.add_paragraph(item, style="List Number" if isinstance(value, list) else None)
                if rtl:
                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                    p._p.get_or_add_pPr().insert(0, OxmlElement("w:bidi"))
    d.save(OUT / "NexusGraphPro_StoreListing.docx")


PRIVACY_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NexusGraph Pro — Privacy policy</title>
<style>body{font-family:'Segoe UI',Tahoma,sans-serif;max-width:860px;margin:40px auto;padding:0 20px;line-height:1.6;color:#14202b}
h1{font-size:28px}h2{font-size:20px;margin-top:28px}.ar{direction:rtl;text-align:right;border-top:1px solid #dce3ea;margin-top:48px;padding-top:24px}
.muted{color:#5b6b7b}</style></head><body>
<h1>NexusGraph Pro — Privacy policy</h1>
<p class="muted">Publisher: Jotech · Effective date: 30 November 2026 · <a href="#ar">العربية</a></p>
<h2>Summary</h2>
<p>NexusGraph Pro works entirely on your computer. It does not collect, transmit, sell or share any personal data. It has no account, no advertising, no analytics and no telemetry, and it makes no network connections.</p>
<h2>What the app reads</h2>
<p>The app reads only the folders and files that you add to its library, and the drafts or text that you choose to check. It reads them to build a local search index and to compare the figures they contain. It never modifies, moves, uploads or deletes your documents.</p>
<h2>What the app stores, and where</h2>
<ul>
<li><b>Local index</b> — passages of text, extracted figures and topic words from your files, stored in a database in your Windows user profile (the app's local data folder).</li>
<li><b>Settings</b> — your preferences and the list of folders and files you added.</li>
<li><b>Radar history</b> — the names of the last drafts you checked and their result counts.</li>
<li><b>Log files</b> — technical messages such as file names, error descriptions and timings, used for troubleshooting. Logs never contain document content.</li>
</ul>
<p>This data never leaves your computer. You can delete the index at any time (Settings › Remove all sources, or Rebuild index), and uninstalling the app removes its data folder.</p>
<h2>Files the app creates for you</h2>
<p>When you export a report or an image, or install the sample library, the app writes those files only to the location you choose or to your Documents folder.</p>
<h2>Links</h2>
<p>The <i>Privacy policy</i> and <i>Email support</i> buttons open this page in your web browser or your email program only when you click them.</p>
<h2>Children</h2>
<p>The app does not collect information from anyone, including children.</p>
<h2>Changes and contact</h2>
<p>If this policy changes, the new version will be published at this address with a new effective date. Questions: <a href="mailto:haymohsen@gmail.com">haymohsen@gmail.com</a>.</p>
<div class="ar" id="ar">
<h1>NexusGraph Pro — سياسة الخصوصية</h1>
<p class="muted">الناشر: Jotech · تاريخ السريان: 30 نوفمبر 2026</p>
<h2>الملخص</h2>
<p>يعمل NexusGraph Pro بالكامل على جهازك. لا يجمع أي بيانات شخصية ولا يرسلها ولا يبيعها ولا يشاركها، ولا يحتوي على حسابات أو إعلانات أو أدوات تحليل أو قياس عن بُعد، ولا يتصل بالشبكة.</p>
<h2>ما الذي يقرؤه التطبيق</h2>
<p>يقرأ التطبيق فقط المجلدات والملفات التي تضيفها إلى مكتبته، والمسودات أو النصوص التي تختار فحصها، وذلك لبناء فهرس بحث محلي ومقارنة الأرقام الواردة فيها. لا يعدّل مستنداتك ولا ينقلها ولا يرفعها ولا يحذفها أبداً.</p>
<h2>ما الذي يحفظه التطبيق وأين</h2>
<ul>
<li><b>الفهرس المحلي</b> — مقاطع نصية وأرقام مستخرجة وكلمات المواضيع من ملفاتك، محفوظة في قاعدة بيانات داخل ملف المستخدم في Windows.</li>
<li><b>الإعدادات</b> — تفضيلاتك وقائمة المجلدات والملفات التي أضفتها.</li>
<li><b>سجل الرادار</b> — أسماء آخر المسودات التي فحصتها وأعداد نتائجها.</li>
<li><b>ملفات السجل</b> — رسائل تقنية مثل أسماء الملفات ووصف الأخطاء والأوقات لأغراض استكشاف الأخطاء، ولا تحتوي أبداً على محتوى المستندات.</li>
</ul>
<p>لا تغادر هذه البيانات جهازك. يمكنك حذف الفهرس في أي وقت (الإعدادات › إزالة كل المصادر أو إعادة بناء الفهرس)، وإلغاء تثبيت التطبيق يحذف مجلد بياناته.</p>
<h2>الملفات التي ينشئها التطبيق لك</h2>
<p>عند تصدير تقرير أو صورة أو تثبيت المكتبة النموذجية، يكتب التطبيق هذه الملفات فقط في المكان الذي تختاره أو في مجلد المستندات.</p>
<h2>الروابط</h2>
<p>يفتح زرّا «سياسة الخصوصية» و«مراسلة الدعم» هذه الصفحة في المتصفح أو برنامج البريد فقط عندما تنقر عليهما.</p>
<h2>الأطفال</h2>
<p>لا يجمع التطبيق معلومات من أي شخص، بمن في ذلك الأطفال.</p>
<h2>التغييرات والتواصل</h2>
<p>عند تغيير هذه السياسة ستُنشر النسخة الجديدة على هذا العنوان بتاريخ سريان جديد. للاستفسارات: <a href="mailto:haymohsen@gmail.com">haymohsen@gmail.com</a>.</p>
</div></body></html>
"""

SUPPORT_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>NexusGraph Pro — Support</title>
<style>body{font-family:'Segoe UI',Tahoma,sans-serif;max-width:860px;margin:40px auto;padding:0 20px;line-height:1.6;color:#14202b}
h1{font-size:28px}h2{font-size:19px;margin-top:26px}.ar{direction:rtl;text-align:right;border-top:1px solid #dce3ea;margin-top:48px;padding-top:24px}
.muted{color:#5b6b7b}code{background:#eef2f6;padding:1px 5px;border-radius:4px}</style></head><body>
<h1>NexusGraph Pro — Support</h1>
<p class="muted">Publisher: Jotech · Email: <a href="mailto:haymohsen@gmail.com">haymohsen@gmail.com</a> · <a href="#ar">العربية</a></p>
<p>Please include the text from <b>Help &amp; About › Copy diagnostic info</b> in your email. It contains no document content.</p>
<h2>Getting started</h2>
<p>Open the app and choose <b>Add a folder</b>, or <b>Try the sample library</b> to explore every feature with ready-made files. Then open <b>Contradiction Radar</b> and choose <b>Check the sample draft</b>.</p>
<h2>Which files are supported?</h2>
<p>PDF (with selectable text), DOCX, XLSX, PPTX, Markdown (.md), plain text (.txt) and CSV. Older .doc, .xls and .ppt files must be saved in the newer formats first. Scanned PDFs without a text layer appear in the Library as <i>No text found</i>.</p>
<h2>A file shows "Password protected", "Damaged" or "Took too long"</h2>
<p>The Library page explains the reason for every file it could not read. Remove the password, re-save the file, or check that it opens in its own program. Each file is read in an isolated helper process with a time limit, so a problem file never affects the rest of your library.</p>
<h2>Why was a figure flagged as a conflict?</h2>
<p>The Radar pairs statements that describe the same topic (for example “Total project budget”) and the same kind of quantity, converts units (MW and kW, million and billion) and compares the values. Differences up to the tolerance in Settings (1% by default) count as equal. If a pair is not really a conflict, click <b>Not a conflict</b>; you can restore hidden pairs in Settings.</p>
<h2>Does it upload my documents?</h2>
<p>No. The app works offline, has no account and makes no network connections. See the privacy policy.</p>
<h2>Where is my data?</h2>
<p>The index, settings and logs are in the app's local data folder (Settings › Open data folder). Removing sources or uninstalling never deletes your own documents.</p>
<h2>Keyboard shortcuts</h2>
<p><code>Ctrl+F</code> search · <code>Ctrl+O</code> add folder · <code>Ctrl+Shift+O</code> add files · <code>Ctrl+R</code> check a draft · <code>F5</code> rescan · <code>Ctrl+1…6</code> pages · <code>Ctrl+,</code> settings · <code>F1</code> help</p>
<div class="ar" id="ar">
<h1>NexusGraph Pro — الدعم</h1>
<p class="muted">الناشر: Jotech · البريد: <a href="mailto:haymohsen@gmail.com">haymohsen@gmail.com</a></p>
<p>يُرجى إرفاق نص <b>المساعدة وحول التطبيق › نسخ معلومات التشخيص</b> في رسالتك، وهو لا يتضمن أي محتوى من مستنداتك.</p>
<h2>البدء</h2>
<p>افتح التطبيق واختر <b>إضافة مجلد</b>، أو <b>جرّب المكتبة النموذجية</b> لاستكشاف كل الميزات بملفات جاهزة، ثم افتح <b>رادار التناقضات</b> واختر <b>افحص المسودة النموذجية</b>.</p>
<h2>ما الملفات المدعومة؟</h2>
<p>PDF (بنص قابل للتحديد) وDOCX وXLSX وPPTX وMarkdown وTXT وCSV. احفظ ملفات .doc و.xls و.ppt القديمة بالصيغ الأحدث أولاً. تظهر ملفات PDF الممسوحة ضوئياً دون طبقة نصية في المكتبة بحالة <i>لا يوجد نص</i>.</p>
<h2>يظهر ملف بحالة «محمي بكلمة مرور» أو «تالف» أو «استغرق وقتاً طويلاً»</h2>
<p>تشرح صفحة المكتبة سبب تعذّر قراءة كل ملف. أزل كلمة المرور أو أعد حفظ الملف أو تأكد أنه يُفتح في برنامجه. يُقرأ كل ملف في عملية مساعدة معزولة ومحدودة الوقت، فلا يؤثر ملف معيب على بقية مكتبتك.</p>
<h2>لماذا نُبّه على رقم كتناقض؟</h2>
<p>يقرن الرادار العبارات التي تصف الموضوع نفسه (مثل «الميزانية الإجمالية للمشروع») ونوع الكمية نفسه، ويوحّد الوحدات (ميغاواط وكيلوواط، المليون والمليار) ثم يقارن القيم. تُعدّ الفروق ضمن هامش التسامح في الإعدادات (1% افتراضياً) متساوية. إن لم يكن الزوج تناقضاً فعلاً فانقر <b>ليس تناقضاً</b>، ويمكنك استعادة الأزواج المخفية من الإعدادات.</p>
<h2>هل يرفع التطبيق مستنداتي؟</h2>
<p>لا. يعمل التطبيق دون إنترنت، ولا يحتوي على حسابات، ولا يتصل بالشبكة. راجع سياسة الخصوصية.</p>
<h2>أين بياناتي؟</h2>
<p>الفهرس والإعدادات والسجلات في مجلد بيانات التطبيق المحلي (الإعدادات › فتح مجلد البيانات). إزالة المصادر أو إلغاء التثبيت لا يحذف مستنداتك أبداً.</p>
</div></body></html>
"""


def main() -> int:
    errors = check("en-US", EN) + check("ar-SA", AR)
    OUT.mkdir(parents=True, exist_ok=True)
    write_lang("en-US", EN)
    write_lang("ar-SA", AR)
    write_docx()
    (OUT / "PrivacyPolicy").mkdir(exist_ok=True)
    (OUT / "PrivacyPolicy" / "privacy-policy.html").write_text(PRIVACY_HTML, encoding="utf-8")
    (OUT / "Support").mkdir(exist_ok=True)
    (OUT / "Support" / "support.html").write_text(SUPPORT_HTML, encoding="utf-8")
    for e in errors:
        print("LIMIT:", e)
    print(f"Listing written to {OUT} ({'OK' if not errors else str(len(errors)) + ' problem(s)'})")
    for code, data in (("en-US", EN), ("ar-SA", AR)):
        print(f"  {code}: description {len(data['04_Description'])} chars, {len(data['05_ProductFeatures'])} features, "
              f"{sum(len(t.split()) for t in data['07_SearchTerms'])} search words")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
