"""Generate the bundled sample library (fictional pilot project) used by "Try the sample library".

Run from the Source folder:  python tools/make_samples.py
Output: src/nexusgraph/samples/library/* and src/nexusgraph/samples/drafts/*
"""
from __future__ import annotations

import csv
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "src" / "nexusgraph" / "samples"
LIB = OUT / "library"
DRAFTS = OUT / "drafts"
LIB_AR = OUT / "library_ar"
DRAFTS_AR = OUT / "drafts_ar"


def make_xlsx(path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "Budget"
    ws.append(["Budget line", "Amount (USD)", "Status"])
    for row in [
        ("Electrolyzer capex", 4_200_000, "Approved"),
        ("Solar PV plant", 3_100_000, "Approved"),
        ("Storage and compression", 1_450_000, "Approved"),
        ("Grid connection", 850_000, "Approved"),
        ("Total project budget", 9_600_000, "Approved"),
    ]:
        ws.append(row)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F766E")
    for r in range(2, 7):
        ws.cell(r, 2).number_format = "#,##0"
    ws.column_dimensions["A"].width = 30
    ws.column_dimensions["B"].width = 16

    t = wb.create_sheet("Technical")
    t.append(["Parameter", "Value"])
    t.append(["Electrolyzer capacity (MW)", 5])
    t.append(["Solar PV capacity (MW)", 12])
    t.append(["Electrolyzer efficiency", 0.685])
    t.cell(4, 2).number_format = "0.0%"
    t.append(["Maintenance margin", 0.128])
    t.cell(5, 2).number_format = "0.0%"
    t.append(["Hydrogen output (t/yr)", 620])
    t.append(["Storage pressure (bar)", 350])
    t.append(["Commissioning year", 2027])
    for c in t[1]:
        c.font = Font(bold=True)
    t.column_dimensions["A"].width = 32
    wb.properties.creator = "NexusGraph Pro sample"
    wb.save(path)


def make_docx(path: Path, draft: bool = False) -> None:
    import docx
    from docx.shared import Pt

    d = docx.Document()
    d.core_properties.author = "NexusGraph Pro sample"
    style = d.styles["Normal"]
    style.font.name = "Segoe UI"
    style.font.size = Pt(11)
    if not draft:
        d.add_heading("North Valley Green Hydrogen Pilot — Feasibility Study", 0)
        d.add_heading("Executive summary", 1)
        d.add_paragraph(
            "This study assesses a solar-powered green hydrogen pilot plant at the North Valley site. "
            "The plant combines a photovoltaic field, an electrolyzer, compression and storage."
        )
        d.add_paragraph("The total project budget is USD 9.6 million.")
        d.add_paragraph("The electrolyzer efficiency is 68.5% (LHV basis).")
        d.add_paragraph("Annual hydrogen production of 620 tons per year is expected.")
        d.add_heading("Technical design", 1)
        d.add_paragraph("Electrolyzer capacity: 5 MW")
        d.add_paragraph("Solar PV capacity: 12 MW")
        d.add_paragraph("Storage pressure: 350 bar")
        d.add_paragraph("Water consumption: 9 L/kg of hydrogen.")
        d.add_heading("Economics", 1)
        d.add_paragraph("Levelized cost of hydrogen (LCOH) of approximately 4.8 USD/kg.")
        d.add_paragraph("Expected payback: 7 years")
        d.add_heading("Main risks", 1)
        table = d.add_table(rows=1, cols=3)
        table.style = "Light Grid Accent 1"
        hdr = table.rows[0].cells
        hdr[0].text, hdr[1].text, hdr[2].text = "Risk", "Likelihood", "Mitigation"
        for risk in [
            ("Electrolyzer stack degradation", "Medium", "Extended warranty and spare stack"),
            ("Grid connection delay", "Low", "Early application to the utility"),
            ("Water supply interruption", "Low", "On-site storage tank"),
        ]:
            cells = table.add_row().cells
            for i, v in enumerate(risk):
                cells[i].text = v
    else:
        d.add_heading("Investor Update — DRAFT", 0)
        d.add_paragraph("Prepared for the quarterly investor call. Please verify all figures before sending.")
        d.add_heading("Project at a glance", 1)
        d.add_paragraph("Electrolyzer efficiency: 72%")
        d.add_paragraph("Total project budget: $10.4 million")
        d.add_paragraph("Solar PV capacity: 12 MW")
        d.add_paragraph("Electrolyzer capacity: 5 MW")
        d.add_paragraph("Maintenance margin: 12.8%")
        d.add_paragraph("Hydrogen output: 700 tons per year")
        d.add_paragraph("Commissioning year: 2028")
        d.add_paragraph("Expected payback: 6 years")
        d.add_paragraph("Storage tank volume: 300 m3")
        d.add_heading("Next steps", 1)
        d.add_paragraph("Finalise the supplier contracts and confirm the grid connection date.")
    d.save(path)


def make_pptx(path: Path) -> None:
    from pptx import Presentation
    from pptx.util import Inches, Pt

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = "North Valley Pilot — Board Update"
    s.placeholders[1].text = "Status, key figures and timeline"
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Key figures"
    body = s.placeholders[1].text_frame
    body.text = "Electrolyzer capacity: 5 MW"
    for line in ["Solar PV capacity: 12 MW", "Total project budget: $9.6 million", "Expected payback: 7 years"]:
        body.add_paragraph().text = line
    s.notes_slide.notes_text_frame.text = "Figures match the approved 2026 budget."
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "Timeline"
    tf = s.placeholders[1].text_frame
    tf.text = "Commissioning year: 2027"
    tf.add_paragraph().text = "Grid connection works start after permits are issued."
    for p in tf.paragraphs:
        for r in p.runs:
            r.font.size = Pt(24)
    prs.save(path)


def make_pdf(path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QMarginsF, QSizeF
    from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize, QPdfWriter, QTextDocument

    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageMargins(QMarginsF(18, 18, 18, 18), QPageLayout.Millimeter)
    writer.setTitle("North Valley Site Assessment")
    writer.setCreator("NexusGraph Pro sample")
    doc = QTextDocument()
    doc.setDefaultStyleSheet("h1{font-size:20pt;} p{font-size:11pt;}")
    doc.setHtml(
        "<h1>North Valley Site Assessment</h1>"
        "<p>Survey of the candidate plot for the green hydrogen pilot.</p>"
        "<p>Average solar irradiation: 2,150 kWh/m2 per year</p>"
        "<p>Available land area: 25 hectares</p>"
        "<p>Peak grid export capacity: 8 MW</p>"
        "<p>Distance to grid substation: 3.5 km</p>"
        "<p>Water source capacity: 40 m3/day</p>"
        "<p>The plot is flat, unshaded and accessible by an existing road. Soil tests found no constraints "
        "for the foundations of the photovoltaic field or the electrolyzer building.</p>"
    )
    doc.setPageSize(QSizeF(writer.width(), writer.height()))
    doc.print_(writer)
    del writer
    _ = app


def make_markdown(path: Path) -> None:
    path.write_text(
        "# ملخص مشروع الهيدروجين الأخضر التجريبي\n\n"
        "يهدف المشروع إلى إنتاج الهيدروجين الأخضر باستخدام الطاقة الشمسية في موقع الوادي الشمالي.\n\n"
        "## الأرقام الرئيسية\n\n"
        "- بلغت كفاءة المحلل الكهربائي 68.5% في الاختبارات.\n"
        "- تبلغ القدرة الشمسية 12 ميغاواط.\n"
        "- الميزانية الإجمالية للمشروع: 9.6 مليون دولار.\n"
        "- إنتاج الهيدروجين: 620 طن سنوياً.\n"
        "- سنة التشغيل: 2027\n\n"
        "## الخطوات التالية\n\n"
        "استكمال عقود الموردين وتأكيد موعد الربط مع الشبكة الكهربائية.\n",
        encoding="utf-8",
    )


def make_notes(path: Path) -> None:
    path.write_text(
        "Project meeting notes — March\n"
        "=============================\n\n"
        "Attendees: project team, finance, operations.\n\n"
        "Maintenance margin: 13.5% (to be confirmed by finance)\n"
        "Electrolyzer capacity = 5000 kW, unchanged.\n"
        "Hydrogen output: 600 t/yr in the first operating year.\n\n"
        "Action items\n"
        "- Operations to update the water storage plan.\n"
        "- Finance to reconcile the maintenance margin with the approved budget.\n",
        encoding="utf-8",
    )


def make_csv(path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Item", "Supplier", "Price (USD)", "Delivery (weeks)"])
        w.writerow(["Electrolyzer stack", "Supplier A", "1,850,000", "36"])
        w.writerow(["Compressor", "Supplier B", "420,000", "20"])
        w.writerow(["Storage tanks", "Supplier C", "380,000", "16"])


# ----------------------------------------------------------------------------- Arabic sample set
def _rtl_docx_paragraph(p):
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    ppr = p._p.get_or_add_pPr()
    bidi = OxmlElement("w:bidi")
    ppr.insert(0, bidi)
    for r in p.runs:
        rpr = r._r.get_or_add_rPr()
        rtl = OxmlElement("w:rtl")
        rpr.append(rtl)
        rfonts = OxmlElement("w:rFonts")
        rfonts.set(qn("w:cs"), "Segoe UI")
        rpr.append(rfonts)
    return p


def make_docx_ar(path: Path, draft: bool = False) -> None:
    import docx

    d = docx.Document()
    d.core_properties.author = "NexusGraph Pro sample"

    def h(text, level=1):
        _rtl_docx_paragraph(d.add_heading(text, level))

    def para(text):
        _rtl_docx_paragraph(d.add_paragraph(text))

    if not draft:
        h("مشروع الوادي الشمالي التجريبي للهيدروجين الأخضر — دراسة الجدوى", 0)
        h("الملخص التنفيذي")
        para("تقيّم هذه الدراسة محطة تجريبية لإنتاج الهيدروجين الأخضر بالطاقة الشمسية في موقع الوادي الشمالي.")
        para("تبلغ الميزانية الإجمالية للمشروع 9.6 مليون دولار.")
        para("بلغت كفاءة المحلل الكهربائي 68.5% على أساس القيمة الحرارية الدنيا.")
        para("إنتاج الهيدروجين: 620 طن سنوياً.")
        h("التصميم الفني")
        para("قدرة المحلل الكهربائي: 5 ميغاواط")
        para("القدرة الشمسية: 12 ميغاواط")
        para("ضغط التخزين: 350 بار")
        para("استهلاك المياه: 9 لتر/كغ من الهيدروجين.")
        h("الجدوى الاقتصادية")
        para("فترة الاسترداد المتوقعة: 7 سنوات")
    else:
        h("تحديث المستثمرين — مسودة", 0)
        para("أُعدّت للاجتماع الربعي مع المستثمرين. يُرجى التحقق من جميع الأرقام قبل الإرسال.")
        h("المشروع في لمحة")
        for line in (
            "كفاءة المحلل الكهربائي: 72%",
            "الميزانية الإجمالية للمشروع: 10.4 مليون دولار",
            "القدرة الشمسية: 12 ميغاواط",
            "قدرة المحلل الكهربائي: 5 ميغاواط",
            "هامش الصيانة: 12.8%",
            "إنتاج الهيدروجين: 700 طن سنوياً",
            "سنة التشغيل: 2028",
            "فترة الاسترداد المتوقعة: 6 سنوات",
            "حجم خزان التخزين: 300 م3",
        ):
            para(line)
        h("الخطوات التالية")
        para("استكمال عقود الموردين وتأكيد موعد الربط مع الشبكة.")
    d.save(path)


def make_xlsx_ar(path: Path) -> None:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill

    wb = Workbook()
    ws = wb.active
    ws.title = "الميزانية"
    ws.sheet_view.rightToLeft = True
    ws.append(["البند", "المبلغ (دولار)", "الحالة"])
    for row in [
        ("تكلفة المحلل الكهربائي", 4_200_000, "معتمد"),
        ("محطة الطاقة الشمسية", 3_100_000, "معتمد"),
        ("التخزين والضغط", 1_450_000, "معتمد"),
        ("الربط مع الشبكة", 850_000, "معتمد"),
        ("الميزانية الإجمالية للمشروع", 9_600_000, "معتمد"),
    ]:
        ws.append(row)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="0F766E")
    for r in range(2, 7):
        ws.cell(r, 2).number_format = "#,##0"
    ws.column_dimensions["A"].width = 32
    ws.column_dimensions["B"].width = 18
    t = wb.create_sheet("المواصفات الفنية")
    t.sheet_view.rightToLeft = True
    t.append(["المؤشر", "القيمة"])
    t.append(["قدرة المحلل الكهربائي (ميغاواط)", 5])
    t.append(["القدرة الشمسية (ميغاواط)", 12])
    t.append(["كفاءة المحلل الكهربائي", 0.685])
    t.cell(4, 2).number_format = "0.0%"
    t.append(["هامش الصيانة", 0.128])
    t.cell(5, 2).number_format = "0.0%"
    t.append(["إنتاج الهيدروجين (طن/سنة)", 620])
    t.append(["ضغط التخزين (بار)", 350])
    t.append(["سنة التشغيل", 2027])
    t.column_dimensions["A"].width = 34
    for row in t.iter_rows():
        for c in row:
            c.alignment = Alignment(horizontal="right")
    wb.properties.creator = "NexusGraph Pro sample"
    wb.save(path)


def make_pptx_ar(path: Path) -> None:
    from pptx import Presentation
    from pptx.enum.text import PP_ALIGN
    from pptx.util import Inches

    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)

    def rtl(tf):
        for p in tf.paragraphs:
            p.alignment = PP_ALIGN.RIGHT
            p._pPr if hasattr(p, "_pPr") else None
            ppr = p._p.get_or_add_pPr()
            ppr.set("rtl", "1")

    s = prs.slides.add_slide(prs.slide_layouts[0])
    s.shapes.title.text = "مشروع الوادي الشمالي — تحديث مجلس الإدارة"
    s.placeholders[1].text = "الوضع الحالي والأرقام الرئيسية والجدول الزمني"
    rtl(s.shapes.title.text_frame)
    rtl(s.placeholders[1].text_frame)
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "الأرقام الرئيسية"
    body = s.placeholders[1].text_frame
    body.text = "قدرة المحلل الكهربائي: 5 ميغاواط"
    for line in ["القدرة الشمسية: 12 ميغاواط", "الميزانية الإجمالية للمشروع: 9.6 مليون دولار",
                 "فترة الاسترداد المتوقعة: 7 سنوات"]:
        body.add_paragraph().text = line
    rtl(s.shapes.title.text_frame)
    rtl(body)
    s.notes_slide.notes_text_frame.text = "الأرقام مطابقة لميزانية 2026 المعتمدة."
    s = prs.slides.add_slide(prs.slide_layouts[1])
    s.shapes.title.text = "الجدول الزمني"
    tf = s.placeholders[1].text_frame
    tf.text = "سنة التشغيل: 2027"
    tf.add_paragraph().text = "تبدأ أعمال الربط مع الشبكة بعد صدور التصاريح."
    rtl(s.shapes.title.text_frame)
    rtl(tf)
    prs.save(path)


def make_pdf_ar(path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtCore import QMarginsF, QSizeF, Qt
    from PySide6.QtGui import QGuiApplication, QPageLayout, QPageSize, QPdfWriter, QTextDocument, QTextOption

    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    writer = QPdfWriter(str(path))
    writer.setPageSize(QPageSize(QPageSize.A4))
    writer.setPageMargins(QMarginsF(18, 18, 18, 18), QPageLayout.Millimeter)
    writer.setTitle("تقييم موقع الوادي الشمالي")
    writer.setCreator("NexusGraph Pro sample")
    doc = QTextDocument()
    opt = QTextOption()
    opt.setTextDirection(Qt.RightToLeft)
    doc.setDefaultTextOption(opt)
    doc.setHtml(
        "<div dir='rtl'><h1>تقييم موقع الوادي الشمالي</h1>"
        "<p>مسح للقطعة المرشحة لمحطة الهيدروجين الأخضر التجريبية.</p>"
        "<p>المساحة المتاحة: 25 هكتار</p>"
        "<p>قدرة التصدير إلى الشبكة: 8 ميغاواط</p>"
        "<p>المسافة إلى محطة التحويل: 3.5 كم</p>"
        "<p>الأرض مستوية وغير مظللة ويمكن الوصول إليها عبر طريق قائم.</p></div>"
    )
    doc.setPageSize(QSizeF(writer.width(), writer.height()))
    doc.print_(writer)
    del writer
    _ = app


def make_notes_ar(path: Path) -> None:
    path.write_text(
        "محضر اجتماع المشروع — مارس\n\n"
        "الحضور: فريق المشروع، المالية، التشغيل.\n\n"
        "هامش الصيانة: 13.5% (بانتظار تأكيد الإدارة المالية)\n"
        "قدرة المحلل الكهربائي = 5000 كيلوواط دون تغيير.\n"
        "إنتاج الهيدروجين: 600 طن/سنة في سنة التشغيل الأولى.\n\n"
        "المهام\n"
        "- يحدّث فريق التشغيل خطة تخزين المياه.\n"
        "- تطابق الإدارة المالية هامش الصيانة مع الميزانية المعتمدة.\n",
        encoding="utf-8",
    )


def make_markdown_en_in_ar(path: Path) -> None:
    path.write_text(
        "# Project summary (English)\n\n"
        "- Electrolyzer efficiency: 68.5%\n"
        "- Solar PV capacity: 12 MW\n"
        "- Total project budget: USD 9.6 million\n",
        encoding="utf-8",
    )


def make_csv_ar(path: Path) -> None:
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["البند", "المورد", "السعر (دولار)", "مدة التوريد (أسابيع)"])
        w.writerow(["حزمة المحلل الكهربائي", "المورد أ", "1,850,000", "36"])
        w.writerow(["الضاغط", "المورد ب", "420,000", "20"])
        w.writerow(["خزانات التخزين", "المورد ج", "380,000", "16"])


def main() -> None:
    for d in (LIB, DRAFTS, LIB_AR, DRAFTS_AR):
        d.mkdir(parents=True, exist_ok=True)
        for old in d.iterdir():
            old.unlink()
    make_xlsx(LIB / "Approved_Budget_2026.xlsx")
    make_docx(LIB / "Feasibility_Study.docx")
    make_pptx(LIB / "Board_Update.pptx")
    make_pdf(LIB / "Site_Assessment.pdf")
    make_markdown(LIB / "ملخص_المشروع.md")
    make_notes(LIB / "Meeting_Notes_March.txt")
    make_csv(LIB / "Supplier_Quotes.csv")
    make_docx(DRAFTS / "Draft_Investor_Update.docx", draft=True)
    make_xlsx_ar(LIB_AR / "الميزانية_المعتمدة_2026.xlsx")
    make_docx_ar(LIB_AR / "دراسة_الجدوى.docx")
    make_pptx_ar(LIB_AR / "عرض_مجلس_الإدارة.pptx")
    make_pdf_ar(LIB_AR / "تقييم_الموقع.pdf")
    make_notes_ar(LIB_AR / "محضر_اجتماع_مارس.txt")
    make_markdown_en_in_ar(LIB_AR / "Project_Summary_EN.md")
    make_csv_ar(LIB_AR / "عروض_الموردين.csv")
    make_docx_ar(DRAFTS_AR / "مسودة_تحديث_المستثمرين.docx", draft=True)
    for p in sorted(OUT.rglob("*")):
        if p.is_file():
            print(f"{p.relative_to(OUT)}  {p.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
