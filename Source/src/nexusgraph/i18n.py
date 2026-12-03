"""English / Arabic user-interface strings and locale helpers."""
from __future__ import annotations

from typing import Dict, Tuple

_lang = "en"

S: Dict[str, Tuple[str, str]] = {
    # ---------------------------------------------------------------- general
    "app.tagline": ("Private knowledge map & contradiction radar", "خريطة معرفة خاصة ورادار للتناقضات"),
    "nav.home": ("Overview", "نظرة عامة"),
    "nav.search": ("Search", "البحث"),
    "nav.radar": ("Contradiction Radar", "رادار التناقضات"),
    "nav.metrics": ("Metrics", "المؤشرات"),
    "nav.graph": ("Knowledge Map", "خريطة المعرفة"),
    "nav.library": ("Library", "المكتبة"),
    "nav.settings": ("Settings", "الإعدادات"),
    "nav.about": ("Help & About", "المساعدة وحول التطبيق"),
    "nav.offline": ("Works offline · your files stay on this PC", "يعمل دون إنترنت · ملفاتك تبقى على هذا الجهاز"),
    "dialog.cancel": ("Cancel", "إلغاء"),
    "dialog.ok": ("OK", "موافق"),
    "dialog.close": ("Close", "إغلاق"),
    "dialog.remove": ("Remove", "إزالة"),
    "dialog.rebuild": ("Rebuild", "إعادة البناء"),
    "dialog.clear": ("Clear", "مسح"),
    "dialog.reset": ("Reset", "استعادة"),
    "already_running": ("NexusGraph Pro is already running.", "NexusGraph Pro يعمل بالفعل."),
    # ---------------------------------------------------------------- home
    "home.title": ("Overview", "نظرة عامة"),
    "home.subtitle": ("Your library at a glance.", "مكتبتك في لمحة واحدة."),
    "home.hero.title": ("Turn your folders into a searchable knowledge map", "حوِّل مجلداتك إلى خريطة معرفة قابلة للبحث"),
    "home.hero.body": (
        "NexusGraph Pro reads the PDF, DOCX, XLSX, PPTX, Markdown, TXT and CSV files in the folders you choose, "
        "lets you search them with exact page, slide and cell citations, and warns you when a new draft states a "
        "figure that disagrees with your other documents.",
        "يقرأ NexusGraph Pro ملفات PDF وDOCX وXLSX وPPTX وMarkdown وTXT وCSV في المجلدات التي تختارها، "
        "ويتيح لك البحث فيها مع الإشارة الدقيقة إلى الصفحة والشريحة والخلية، وينبّهك عندما تذكر مسودة جديدة "
        "رقماً يخالف ما تقوله مستنداتك الأخرى.",
    ),
    "home.hero.add_folder": ("Add a folder", "إضافة مجلد"),
    "home.hero.try_samples": ("Try the sample library", "جرّب المكتبة النموذجية"),
    "home.hero.privacy": ("Nothing is uploaded. No account. No internet connection needed.",
                          "لا يُرفع أي شيء. لا حساب. لا حاجة إلى الإنترنت."),
    "home.step1.title": ("Add folders", "أضف مجلداتك"),
    "home.step1.body": ("Pick the folders you work in. New and edited files are picked up automatically.",
                        "اختر المجلدات التي تعمل فيها، وستُضاف الملفات الجديدة والمعدّلة تلقائياً."),
    "home.step2.title": ("Search and explore", "ابحث واستكشف"),
    "home.step2.body": ("Find any passage with its page, slide or cell, and see how your documents connect.",
                        "اعثر على أي فقرة مع صفحتها أو شريحتها أو خليتها، وشاهد كيف ترتبط مستنداتك."),
    "home.step3.title": ("Check drafts", "افحص المسودات"),
    "home.step3.body": ("Drop a draft on the Radar to compare every figure with your library before you send it.",
                        "أفلت مسودة على الرادار لمقارنة كل رقم فيها بمكتبتك قبل إرسالها."),
    "home.stat.documents": ("Documents", "المستندات"),
    "home.stat.passages": ("Passages", "المقاطع"),
    "home.stat.facts": ("Numeric facts", "الحقائق الرقمية"),
    "home.stat.inconsistent": ("Inconsistent metrics", "مؤشرات غير متسقة"),
    "home.quick.placeholder": ("Search your library…", "ابحث في مكتبتك…"),
    "home.quick.check": ("Check a draft", "افحص مسودة"),
    "home.quick.add": ("Add folder", "إضافة مجلد"),
    "home.recent_checks": ("Recent radar checks", "آخر فحوص الرادار"),
    "home.no_checks": ("No drafts checked yet. Open the Radar to check one.", "لم تُفحص أي مسودة بعد. افتح الرادار لفحص مسودة."),
    "home.recent_docs": ("Recently indexed", "أحدث الملفات المفهرسة"),
    "home.no_docs": ("Indexed files will be listed here.", "ستظهر الملفات المفهرسة هنا."),
    "home.problems": ("{n} files could not be read", "تعذّرت قراءة {n} ملفات"),
    "home.problems.one": ("1 file could not be read", "تعذّرت قراءة ملف واحد"),
    "home.attention": ("Metrics that disagree across files", "مؤشرات تختلف قيمها بين الملفات"),
    "home.attention_none": ("All repeated figures in your library agree with each other.", "كل الأرقام المتكررة في مكتبتك متطابقة."),
    "home.attention_row": ("{docs} files · spread {spread}%", "{docs} ملفات · تباين {spread}%"),
    "home.view_library": ("View in Library", "عرض في المكتبة"),
    "home.check_row": ("{conflicts} conflicts · {confirmed} confirmed", "{conflicts} تناقض · {confirmed} مؤكد"),
    "home.view_metrics": ("Review metrics", "مراجعة المؤشرات"),
    # ---------------------------------------------------------------- search
    "search.title": ("Search", "البحث"),
    "search.subtitle": ("Ranked search across every indexed file, in Arabic and English.",
                        "بحث مرتّب حسب الصلة في كل الملفات المفهرسة، بالعربية والإنجليزية."),
    "search.placeholder": ("Search words, phrases or \"an exact phrase\"…", "ابحث عن كلمات أو عبارات أو \"عبارة مطابقة\"…"),
    "search.button": ("Search", "بحث"),
    "search.filter.all": ("All file types", "كل أنواع الملفات"),
    "search.tips.title": ("Search tips", "نصائح للبحث"),
    "search.tips.body": (
        "• Word forms match each other: <b>electrolyzer</b> also finds <b>electrolyzers</b>.<br>"
        "• Arabic works with or without diacritics and hamza forms: <b>الكفاءة</b> finds <b>كفاءه</b>.<br>"
        "• Put words in quotes for an exact phrase: <b>\"grid connection\"</b>.<br>"
        "• Partly typed words match by prefix: <b>hydro</b> finds <b>hydrogen</b>.",
        "• تتطابق صيغ الكلمة الواحدة: <b>المحلل</b> تجد <b>محللات</b>.<br>"
        "• يعمل البحث العربي مع التشكيل ودونه ومع اختلاف الهمزات: <b>الكفاءة</b> تجد <b>كفاءه</b>.<br>"
        "• ضع العبارة بين علامتي تنصيص لمطابقتها حرفياً: <b>\"الربط مع الشبكة\"</b>.<br>"
        "• الكلمات غير المكتملة تُطابَق ببدايتها: <b>هيدرو</b> تجد <b>هيدروجين</b>.",
    ),
    "search.no_results": ("No matches for “{q}”", "لا توجد نتائج لـ «{q}»"),
    "search.no_results_hint": ("Try fewer or different words, or check the spelling.", "جرّب كلمات أقل أو مختلفة، أو تحقق من الإملاء."),
    "search.no_library": ("Your library is empty", "مكتبتك فارغة"),
    "search.no_library_hint": ("Add a folder first — search covers indexed files only.", "أضف مجلداً أولاً، فالبحث يشمل الملفات المفهرسة فقط."),
    "search.results": ("{n} results for “{q}”", "{n} نتيجة لـ «{q}»"),
    "search.open": ("Open", "فتح"),
    "search.show": ("Show in folder", "إظهار في المجلد"),
    "search.copy": ("Copy citation", "نسخ الإشارة"),
    "search.copied": ("Citation copied to the clipboard.", "نُسخت الإشارة إلى الحافظة."),
    "search.duplicates": ("+{n} identical copy", "+{n} نسخة مطابقة"),
    "search.under": ("in “{title}”", "ضمن «{title}»"),
    # ---------------------------------------------------------------- radar
    "radar.title": ("Contradiction Radar", "رادار التناقضات"),
    "radar.subtitle": ("Compare every figure in a draft with what your library already says.",
                       "قارن كل رقم في المسودة بما تقوله مكتبتك بالفعل."),
    "radar.drop": ("Drop a draft here to check it", "أفلت مسودة هنا لفحصها"),
    "radar.drop_hint": ("PDF, DOCX, XLSX, PPTX, MD, TXT or CSV — or paste text", "PDF أو DOCX أو XLSX أو PPTX أو MD أو TXT أو CSV — أو الصق نصاً"),
    "radar.choose": ("Choose file…", "اختيار ملف…"),
    "radar.paste": ("Paste text…", "لصق نص…"),
    "radar.sample": ("Check the sample draft", "افحص المسودة النموذجية"),
    "radar.tolerance": ("Differences up to {tol}% count as equal.", "الفروق حتى {tol}% تُعدّ متساوية."),
    "radar.change": ("Change", "تغيير"),
    "radar.checking": ("Checking “{name}”…", "جارٍ فحص «{name}»…"),
    "radar.summary": ("{conflicts} conflicts · {confirmed} confirmed · {new} new values",
                      "{conflicts} تناقض · {confirmed} مؤكد · {new} قيمة جديدة"),
    "radar.result_for": ("Results for “{name}”", "نتائج «{name}»"),
    "radar.tab.conflicts": ("Conflicts", "التناقضات"),
    "radar.tab.confirmed": ("Confirmed", "المؤكدة"),
    "radar.tab.new": ("New values", "قيم جديدة"),
    "radar.draft": ("Draft", "المسودة"),
    "radar.library": ("Library", "المكتبة"),
    "radar.diff": ("Δ {d}%", "فرق {d}%"),
    "radar.diff_years": ("{n} yr apart", "فرق {n} سنة"),
    "radar.open_ref": ("Open source", "فتح المصدر"),
    "radar.dismiss": ("Not a conflict", "ليس تناقضاً"),
    "radar.dismissed": ("Hidden — this pair won't be flagged again.", "أُخفي — لن يُنبَّه على هذا الزوج مجدداً."),
    "radar.copy": ("Copy", "نسخ"),
    "radar.copied": ("Copied to the clipboard.", "نُسخ إلى الحافظة."),
    "radar.export": ("Export report", "تصدير التقرير"),
    "radar.no_conflicts": ("No conflicts found", "لم يُعثر على تناقضات"),
    "radar.no_conflicts_body": ("Every figure that also appears in your library matches it within the tolerance.",
                                "كل رقم يظهر أيضاً في مكتبتك يطابقها ضمن هامش التسامح."),
    "radar.empty_conf": ("No figures in this draft match your library yet.", "لا توجد أرقام في هذه المسودة تطابق مكتبتك بعد."),
    "radar.empty_new": ("Every figure in this draft is already known to your library.", "كل أرقام هذه المسودة معروفة لمكتبتك."),
    "radar.no_claims": ("No figures found in this draft", "لم يُعثر على أرقام في هذه المسودة"),
    "radar.no_claims_body": ("The radar looks for statements such as “Budget: $4.6 million”, “تبلغ القدرة 12 ميغاواط” or table rows with numbers.",
                             "يبحث الرادار عن عبارات مثل «الميزانية: 4.6 مليون دولار» أو «تبلغ القدرة 12 ميغاواط» أو صفوف جداول تحتوي أرقاماً."),
    "radar.empty_library": ("Your library has no figures to compare with yet. Add folders first.",
                            "لا تحتوي مكتبتك على أرقام للمقارنة بعد. أضف مجلدات أولاً."),
    "radar.parse_failed": ("This file could not be read", "تعذّرت قراءة هذا الملف"),
    "radar.dismissed_count": ("{n} hidden as not-a-conflict", "{n} مخفي كغير متناقض"),
    "radar.paste.title": ("Paste text to check", "الصق نصاً لفحصه"),
    "radar.paste.hint": ("Paste an email, a paragraph or a table…", "الصق رسالة بريد أو فقرة أو جدولاً…"),
    "radar.paste.check": ("Check", "فحص"),
    "radar.paste.name": ("Pasted text", "نص ملصوق"),
    "radar.export.saved": ("Report saved: {path}", "حُفظ التقرير: {path}"),
    "radar.live.title": ("Live radar: {name}", "الرادار المباشر: {name}"),
    "radar.live.body": ("{n} figures in this file now disagree with your library.", "{n} أرقام في هذا الملف تخالف الآن مكتبتك."),
    "radar.live.body.one": ("1 figure in this file now disagrees with your library.", "رقم واحد في هذا الملف يخالف الآن مكتبتك."),
    "radar.live.view": ("Review", "مراجعة"),
    "radar.busy": ("A check is already running.", "هناك فحص قيد التشغيل بالفعل."),
    "radar.how": ("How it works: figures are read with their units (MW and kW, million and billion, % and Arabic digits are understood), "
                  "matched to similar statements in your library, and compared after unit conversion.",
                  "طريقة العمل: تُقرأ الأرقام مع وحداتها (تُفهم ميغاواط وكيلوواط، والمليون والمليار، والنسب المئوية والأرقام العربية)، "
                  "وتُطابَق مع العبارات المشابهة في مكتبتك، ثم تُقارن بعد توحيد الوحدات."),
    "severity.HIGH": ("High", "مرتفع"),
    "severity.MEDIUM": ("Medium", "متوسط"),
    "severity.LOW": ("Low", "منخفض"),
    "severity.OK": ("Match", "مطابق"),
    # ---------------------------------------------------------------- metrics
    "metrics.title": ("Metrics", "المؤشرات"),
    "metrics.subtitle": ("Figures your library states more than once, grouped by topic. Spot values that drifted between files.",
                         "الأرقام التي تتكرر في مكتبتك مجمّعة حسب الموضوع، لتكتشف القيم التي تغيّرت بين الملفات."),
    "metrics.filter": ("Filter metrics…", "تصفية المؤشرات…"),
    "metrics.only_varies": ("Only inconsistent", "غير المتسقة فقط"),
    "metrics.col.metric": ("Metric", "المؤشر"),
    "metrics.col.docs": ("Files", "الملفات"),
    "metrics.col.values": ("Values", "القيم"),
    "metrics.col.spread": ("Spread", "التباين"),
    "metrics.col.status": ("Status", "الحالة"),
    "metrics.consistent": ("Consistent", "متسق"),
    "metrics.varies": ("Varies", "متفاوت"),
    "metrics.detail.title": ("Where this metric appears", "أين يظهر هذا المؤشر"),
    "metrics.detail.hint": ("Oldest file first, so you can follow how the value evolved.", "الأقدم أولاً، لتتبّع تطوّر القيمة."),
    "metrics.detail.pick": ("Select a metric to see every file and location that states it.", "اختر مؤشراً لترى كل ملف وموضع يذكره."),
    "metrics.empty": ("No repeated metrics yet", "لا توجد مؤشرات متكررة بعد"),
    "metrics.empty_body": ("A metric appears here when two or more passages state the same kind of figure.",
                           "يظهر المؤشر هنا عندما يذكر مقطعان أو أكثر الرقم نفسه."),
    "metrics.export": ("Export CSV", "تصدير CSV"),
    "metrics.summary": ("{n} metrics · {v} inconsistent", "{n} مؤشر · {v} غير متسق"),
    "metrics.modified": ("File modified {date}", "عُدّل الملف {date}"),
    # ---------------------------------------------------------------- graph
    "graph.title": ("Knowledge Map", "خريطة المعرفة"),
    "graph.subtitle": ("Documents linked through the topics they share. Drag, zoom and click to explore.",
                       "مستندات مترابطة عبر المواضيع المشتركة. اسحب وكبّر وانقر للاستكشاف."),
    "graph.filter": ("Highlight a document or topic…", "إبراز مستند أو موضوع…"),
    "graph.fit": ("Fit to window", "ملاءمة النافذة"),
    "graph.zoom_in": ("Zoom in", "تكبير"),
    "graph.zoom_out": ("Zoom out", "تصغير"),
    "graph.export": ("Export image", "تصدير صورة"),
    "graph.legend.doc": ("Document", "مستند"),
    "graph.legend.concept": ("Topic", "موضوع"),
    "graph.empty": ("Your map will appear here", "ستظهر خريطتك هنا"),
    "graph.empty_body": ("Add a folder with a few documents to see how they connect.", "أضف مجلداً يحتوي بعض المستندات لترى كيف ترتبط."),
    "graph.pick": ("Select a document or topic to see its connections.", "اختر مستنداً أو موضوعاً لترى روابطه."),
    "graph.doc.topics": ("Main topics", "المواضيع الرئيسية"),
    "graph.concept.docs": ("Appears in {n} files", "يظهر في {n} ملفات"),
    "graph.concept.docs.one": ("Appears in 1 file", "يظهر في ملف واحد"),
    "graph.search_concept": ("Search this topic", "البحث عن هذا الموضوع"),
    "graph.exported": ("Image saved: {path}", "حُفظت الصورة: {path}"),
    "graph.topics_count": ("Topics", "المواضيع"),
    # ---------------------------------------------------------------- library
    "library.title": ("Library", "المكتبة"),
    "library.subtitle": ("The folders and files NexusGraph Pro reads. Your files are never changed.",
                         "المجلدات والملفات التي يقرؤها NexusGraph Pro. لا تُعدَّل ملفاتك أبداً."),
    "library.add_folder": ("Add folder", "إضافة مجلد"),
    "library.add_files": ("Add files", "إضافة ملفات"),
    "library.rescan": ("Rescan all", "إعادة الفحص"),
    "library.remove_source": ("Remove", "إزالة"),
    "library.sources": ("Sources", "المصادر"),
    "library.documents": ("Documents", "المستندات"),
    "library.src.watching": ("Live updates on", "التحديث المباشر يعمل"),
    "library.src.not_watching": ("Updated when you rescan", "يُحدَّث عند إعادة الفحص"),
    "library.src.missing": ("Not found", "غير موجود"),
    "library.src.file": ("Single file", "ملف منفرد"),
    "library.col.name": ("Name", "الاسم"),
    "library.col.type": ("Type", "النوع"),
    "library.col.status": ("Status", "الحالة"),
    "library.col.passages": ("Passages", "المقاطع"),
    "library.col.facts": ("Facts", "الحقائق"),
    "library.col.indexed": ("Indexed", "تاريخ الفهرسة"),
    "library.col.folder": ("Folder", "المجلد"),
    "library.filter.all": ("All", "الكل"),
    "library.filter.ok": ("Indexed", "مفهرس"),
    "library.filter.problems": ("Need attention", "تحتاج انتباهاً"),
    "library.filter.duplicates": ("Duplicates", "نسخ مكررة"),
    "library.filter_placeholder": ("Filter by name…", "تصفية بالاسم…"),
    "library.ctx.open": ("Open", "فتح"),
    "library.ctx.show": ("Show in folder", "إظهار في المجلد"),
    "library.ctx.reindex": ("Read again", "إعادة القراءة"),
    "library.ctx.check": ("Check against library", "فحص مقابل المكتبة"),
    "library.remove_confirm.title": ("Remove from library?", "إزالة من المكتبة؟"),
    "library.remove_confirm.body": ("“{name}” will no longer be searched. Nothing is deleted from your PC.",
                                    "لن يُبحث في «{name}» بعد الآن. لن يُحذف أي شيء من جهازك."),
    "library.empty": ("No sources yet", "لا توجد مصادر بعد"),
    "library.empty_body": ("Add a folder or individual files to start.", "أضف مجلداً أو ملفات منفردة للبدء."),
    "library.duplicate_of": ("Duplicate of {name}", "نسخة مطابقة لـ {name}"),
    "library.counts": ("{docs} documents · {problems} need attention", "{docs} مستند · {problems} تحتاج انتباهاً"),
    "library.excluded": ("{n} files removed from watched folders are skipped.", "يُتخطّى {n} ملفات أُزيلت من المجلدات المراقبة."),
    "library.excluded.one": ("1 file removed from a watched folder is skipped.", "يُتخطّى ملف واحد أُزيل من مجلد مراقب."),
    "library.restore_excluded": ("Add them back", "إعادتها إلى المكتبة"),
    "library.select_hint": ("Select a document to see details.", "اختر مستنداً لعرض تفاصيله."),
    # ---------------------------------------------------------------- statuses
    "status.ok": ("Indexed", "مفهرس"),
    "status.empty": ("No text found", "لا يوجد نص"),
    "status.too_large": ("Too large", "كبير جداً"),
    "status.encrypted": ("Password protected", "محمي بكلمة مرور"),
    "status.unsupported": ("Unsupported", "غير مدعوم"),
    "status.invalid": ("Damaged or invalid", "تالف أو غير صالح"),
    "status.timeout": ("Took too long", "استغرق وقتاً طويلاً"),
    "status.error": ("Could not be read", "تعذّرت القراءة"),
    "status.missing": ("Missing", "مفقود"),
    "reason.no_text_layer": ("This PDF has no selectable text (it may be a scanned image).", "لا يحتوي ملف PDF هذا على نص قابل للتحديد (قد يكون صورة ممسوحة)."),
    "reason.no_text": ("The file contains no readable text.", "لا يحتوي الملف على نص قابل للقراءة."),
    "reason.empty_file": ("The file is empty.", "الملف فارغ."),
    "reason.file_too_large": ("Larger than the size limit set in Settings.", "أكبر من حد الحجم المحدد في الإعدادات."),
    "reason.text_too_large": ("Text files larger than 64 MB are not indexed.", "لا تُفهرس الملفات النصية الأكبر من 64 ميغابايت."),
    "reason.zip_uncompressed_too_large": ("The file expands to more than 1.5 GB and was not opened.", "يتمدد الملف لأكثر من 1.5 غيغابايت ولم يُفتح."),
    "reason.password_protected": ("Remove the password to index it.", "أزل كلمة المرور لفهرسته."),
    "reason.zip_bomb": ("The compressed content looks unsafe and was not opened.", "يبدو المحتوى المضغوط غير آمن ولم يُفتح."),
    "reason.zip_too_many_entries": ("The file contains an unusual number of parts and was not opened.", "يحتوي الملف على عدد غير معتاد من الأجزاء ولم يُفتح."),
    "reason.binary_content": ("The file contains binary data, not text.", "يحتوي الملف على بيانات ثنائية وليس نصاً."),
    "reason.damaged_file": ("The file is damaged or is not really in this format.", "الملف تالف أو ليس بهذه الصيغة فعلاً."),
    "reason.not_ooxml": ("The file is not a valid Office Open XML document.", "الملف ليس مستند Office Open XML صالحاً."),
    "reason.not_pdf": ("The file is not a valid PDF.", "الملف ليس PDF صالحاً."),
    "reason.timeout": ("Reading stopped after the time limit; the file may be malformed.", "توقفت القراءة بعد انتهاء المهلة؛ قد يكون الملف معيباً."),
    "reason.permission_denied": ("Windows denied access to this file.", "رفض Windows الوصول إلى هذا الملف."),
    "reason.truncated": ("Very large file: only the first part was indexed.", "ملف كبير جداً: فُهرس الجزء الأول فقط."),
    "reason.parser_crashed": ("The reader stopped unexpectedly on this file.", "توقف القارئ بشكل غير متوقع عند هذا الملف."),
    "reason.internal_error": ("An internal error occurred; details are in the log.", "حدث خطأ داخلي؛ التفاصيل في السجل."),
    "reason.not_found": ("The file was not found.", "لم يُعثر على الملف."),
    "reason.unsupported_format": ("This file type is not supported.", "نوع الملف هذا غير مدعوم."),
    "reason.out_of_memory": ("Not enough memory to read this file.", "لا توجد ذاكرة كافية لقراءة هذا الملف."),
    "reason.cancelled": ("Reading was cancelled.", "أُلغيت القراءة."),
    # ---------------------------------------------------------------- settings
    "settings.title": ("Settings", "الإعدادات"),
    "settings.subtitle": ("Changes are saved automatically.", "تُحفظ التغييرات تلقائياً."),
    "settings.appearance": ("Appearance", "المظهر"),
    "settings.theme": ("Theme", "السمة"),
    "settings.theme.system": ("Use Windows setting", "حسب إعداد Windows"),
    "settings.theme.light": ("Light", "فاتح"),
    "settings.theme.dark": ("Dark", "داكن"),
    "settings.language": ("Language", "اللغة"),
    "settings.lang.auto": ("Use Windows language", "حسب لغة Windows"),
    "settings.library": ("Library", "المكتبة"),
    "settings.auto_watch": ("Watch folders for changes", "مراقبة المجلدات لرصد التغييرات"),
    "settings.auto_watch.hint": ("New and edited files are indexed a few seconds after you save them.",
                                 "تُفهرس الملفات الجديدة والمعدّلة بعد ثوانٍ من حفظها."),
    "settings.skip_hidden": ("Skip hidden and system folders", "تخطّي المجلدات المخفية ومجلدات النظام"),
    "settings.max_size": ("Largest file to read", "أكبر حجم ملف للقراءة"),
    "settings.mb": (" MB", " ميغابايت"),
    "settings.radar": ("Contradiction Radar", "رادار التناقضات"),
    "settings.tolerance": ("Tolerance", "هامش التسامح"),
    "settings.tolerance.hint": ("Values that differ by less than this percentage are treated as equal.",
                                "تُعدّ القيم التي يقل فرقها عن هذه النسبة متساوية."),
    "settings.live": ("Live radar alerts", "تنبيهات الرادار المباشرة"),
    "settings.live.hint": ("When a watched file changes, its figures are checked against the rest of the library.",
                           "عند تغيّر ملف مراقَب تُفحص أرقامه مقابل بقية المكتبة."),
    "settings.restore_dismissed": ("Restore hidden conflicts", "استعادة التناقضات المخفية"),
    "settings.restored": ("{n} hidden conflicts will be shown again.", "ستظهر {n} تناقضات مخفية مجدداً."),
    "settings.graph": ("Knowledge Map", "خريطة المعرفة"),
    "settings.max_concepts": ("Topics shown on the map", "عدد المواضيع على الخريطة"),
    "settings.behavior": ("Behavior", "السلوك"),
    "settings.close_to_tray": ("Keep running in the notification area when the window is closed",
                               "الاستمرار في العمل في منطقة الإشعارات عند إغلاق النافذة"),
    "settings.data": ("Data and privacy", "البيانات والخصوصية"),
    "settings.data.body": ("The index is stored only on this PC. Deleting it never deletes your documents.",
                           "يُخزَّن الفهرس على هذا الجهاز فقط، وحذفه لا يحذف مستنداتك أبداً."),
    "settings.open_data": ("Open data folder", "فتح مجلد البيانات"),
    "settings.rebuild": ("Rebuild index", "إعادة بناء الفهرس"),
    "settings.clear": ("Remove all sources", "إزالة كل المصادر"),
    "settings.reset": ("Reset settings", "استعادة الإعدادات الافتراضية"),
    "settings.rebuild_confirm": ("Rebuild the index from scratch? All sources will be read again.",
                                 "إعادة بناء الفهرس من البداية؟ ستُقرأ كل المصادر مجدداً."),
    "settings.clear_confirm": ("Remove every source and all indexed data? Your files on this PC are not affected.",
                               "إزالة كل المصادر وجميع البيانات المفهرسة؟ لن تتأثر ملفاتك على هذا الجهاز."),
    "settings.reset_confirm": ("Restore every setting to its default value? Your sources are kept.",
                               "استعادة كل الإعدادات إلى قيمها الافتراضية؟ ستبقى مصادرك كما هي."),
    "settings.saved": ("Settings saved.", "حُفظت الإعدادات."),
    "settings.save_failed": ("Settings could not be saved; see the log.", "تعذّر حفظ الإعدادات؛ راجع السجل."),
    # ---------------------------------------------------------------- about
    "about.title": ("Help & About", "المساعدة وحول التطبيق"),
    "about.subtitle": ("Version {v} · Published by Jotech", "الإصدار {v} · نشر Jotech"),
    "about.privacy.title": ("Privacy", "الخصوصية"),
    "about.privacy.body": (
        "NexusGraph Pro works entirely on this PC. It makes no network connections and has no account, ads or analytics. "
        "It reads only the folders and files you add, never changes them, and stores its index, settings and logs in your "
        "user profile. Logs contain file names and errors, never document content.",
        "يعمل NexusGraph Pro بالكامل على هذا الجهاز، ولا يتصل بالشبكة، ولا يحتوي على حسابات أو إعلانات أو تحليلات. "
        "يقرأ فقط المجلدات والملفات التي تضيفها دون تعديلها، ويحفظ الفهرس والإعدادات والسجلات في ملف المستخدم لديك. "
        "تحتوي السجلات على أسماء الملفات والأخطاء فقط، ولا تحتوي على محتوى المستندات أبداً.",
    ),
    "about.privacy_policy": ("Privacy policy", "سياسة الخصوصية"),
    "about.support": ("Email support", "مراسلة الدعم"),
    "about.copy_diag": ("Copy diagnostic info", "نسخ معلومات التشخيص"),
    "about.logs": ("Open log folder", "فتح مجلد السجلات"),
    "about.diag_copied": ("Diagnostic info copied. It contains no document content.", "نُسخت معلومات التشخيص، وهي لا تتضمن أي محتوى من المستندات."),
    "about.shortcuts": ("Keyboard shortcuts", "اختصارات لوحة المفاتيح"),
    "about.licenses": ("Third-party components", "مكونات من أطراف ثالثة"),
    "about.how.title": ("How it works", "كيف يعمل"),
    "about.how.body": (
        "<b>Indexing.</b> Each file is read in a separate, time-limited helper process, split into passages with exact "
        "locations (page, paragraph, sheet row, slide) and stored in a local database.<br><br>"
        "<b>Search.</b> Results are ranked by relevance (BM25) with Arabic and English normalisation and light stemming. "
        "It is keyword search, not an online AI service.<br><br>"
        "<b>Radar.</b> Statements that pair a topic with a number are extracted with their units, then compared with "
        "similar statements elsewhere in your library after unit conversion. Always confirm a flagged figure in the source.",
        "<b>الفهرسة.</b> يُقرأ كل ملف في عملية مساعدة مستقلة ومحدودة الوقت، ويُقسَّم إلى مقاطع مع مواضعها الدقيقة "
        "(صفحة، فقرة، صف في ورقة، شريحة) ثم يُحفظ في قاعدة بيانات محلية.<br><br>"
        "<b>البحث.</b> تُرتَّب النتائج حسب الصلة (BM25) مع توحيد الكتابة العربية والإنجليزية وتجذيع خفيف. "
        "إنه بحث بالكلمات وليس خدمة ذكاء اصطناعي عبر الإنترنت.<br><br>"
        "<b>الرادار.</b> تُستخرج العبارات التي تربط موضوعاً برقم مع وحداتها، ثم تُقارن بالعبارات المشابهة في مكتبتك "
        "بعد توحيد الوحدات. تحقّق دائماً من الرقم المنبَّه عليه في مصدره.",
    ),
    "shortcut.search": ("Search", "البحث"),
    "shortcut.add": ("Add folder", "إضافة مجلد"),
    "shortcut.add_files": ("Add files", "إضافة ملفات"),
    "shortcut.check": ("Check a draft", "فحص مسودة"),
    "shortcut.rescan": ("Rescan library", "إعادة فحص المكتبة"),
    "shortcut.pages": ("Go to page 1–6", "الانتقال إلى الصفحات 1–6"),
    "shortcut.settings": ("Settings", "الإعدادات"),
    "shortcut.help": ("Help & About", "المساعدة"),
    # ---------------------------------------------------------------- tray
    "tray.open": ("Open NexusGraph Pro", "فتح NexusGraph Pro"),
    "tray.check": ("Check a draft…", "فحص مسودة…"),
    "tray.pause": ("Pause live updates", "إيقاف التحديث المباشر مؤقتاً"),
    "tray.resume": ("Resume live updates", "استئناف التحديث المباشر"),
    "tray.quit": ("Quit", "خروج"),
    "tray.hint": ("NexusGraph Pro is still running in the notification area and keeps your library up to date. Choose Quit in its menu to exit.",
                  "ما زال NexusGraph Pro يعمل في منطقة الإشعارات ويحافظ على تحديث مكتبتك. اختر «خروج» من قائمته للإغلاق."),
    # ---------------------------------------------------------------- progress & toasts
    "progress.indexing": ("Reading {done} of {total} · {name}", "قراءة {done} من {total} · {name}"),
    "progress.scanning": ("Looking for files…", "البحث عن الملفات…"),
    "progress.cancel": ("Cancel", "إلغاء"),
    "progress.done": ("Library up to date · {indexed} read, {removed} removed, {problems} need attention",
                      "المكتبة محدّثة · قُرئ {indexed}، وأُزيل {removed}، و{problems} تحتاج انتباهاً"),
    "progress.cancelled": ("Indexing cancelled. Already-read files remain searchable.", "أُلغيت الفهرسة. تبقى الملفات المقروءة قابلة للبحث."),
    "status.ready": ("{docs} documents · offline", "{docs} مستند · دون إنترنت"),
    "status.watching": ("watching {n} folders", "مراقبة {n} مجلدات"),
    "status.watching.one": ("watching 1 folder", "مراقبة مجلد واحد"),
    "status.paused": ("live updates paused", "التحديث المباشر متوقف"),
    "toast.folder_added": ("Folder added. Reading files in the background…", "أُضيف المجلد. تجري قراءة الملفات في الخلفية…"),
    "toast.files_added": ("{n} files added.", "أُضيفت {n} ملفات."),
    "toast.files_added.one": ("1 file added.", "أُضيف ملف واحد."),
    "toast.already": ("That folder is already in your library.", "هذا المجلد موجود بالفعل في مكتبتك."),
    "toast.inside": ("This folder is already covered by “{parent}”.", "هذا المجلد مشمول بالفعل ضمن «{parent}»."),
    "toast.samples": ("Sample library added. Try the Radar with the sample draft.", "أُضيفت المكتبة النموذجية. جرّب الرادار مع المسودة النموذجية."),
    "toast.samples_failed": ("The sample library could not be copied: {err}", "تعذّر نسخ المكتبة النموذجية: {err}"),
    "toast.recovered": ("The library index was damaged and has been rebuilt. Your files are being read again.",
                        "كان فهرس المكتبة تالفاً وأُعيد بناؤه. تجري قراءة ملفاتك من جديد."),
    "toast.migrated": ("Your folders from version 1 were imported.", "استُوردت مجلداتك من الإصدار 1."),
    "toast.open_failed": ("Could not open the file: {err}", "تعذّر فتح الملف: {err}"),
    "toast.missing": ("The file no longer exists: {name}", "الملف لم يعد موجوداً: {name}"),
    "toast.export_failed": ("Could not save the file: {err}", "تعذّر حفظ الملف: {err}"),
    "toast.unsupported": ("This file type is not supported.", "نوع الملف هذا غير مدعوم."),
    "toast.rebuilding": ("Rebuilding the index…", "جارٍ إعادة بناء الفهرس…"),
    "toast.cleared": ("All sources were removed from the library.", "أُزيلت كل المصادر من المكتبة."),
    "toast.reset": ("Settings restored to their defaults.", "استُعيدت الإعدادات الافتراضية."),
    "toast.source_removed": ("Removed from the library.", "أُزيل من المكتبة."),
    "toast.watch_failed": ("Live updates are unavailable for {n} folders; use Rescan to refresh them.",
                           "التحديث المباشر غير متاح لـ {n} مجلد؛ استخدم إعادة الفحص لتحديثها."),
    "error.title": ("Something went wrong", "حدث خطأ ما"),
    "error.body": ("NexusGraph Pro hit an unexpected problem and recovered. Details were written to the log.",
                   "واجه NexusGraph Pro مشكلة غير متوقعة وتعافى منها. كُتبت التفاصيل في السجل."),
    "error.db": ("The library database reported a problem. Try Settings › Rebuild index.",
                 "أبلغت قاعدة بيانات المكتبة عن مشكلة. جرّب الإعدادات › إعادة بناء الفهرس."),
    "filedialog.drafts": ("Documents", "المستندات"),
    "filedialog.choose_folder": ("Choose a folder to add", "اختر مجلداً لإضافته"),
    "filedialog.choose_files": ("Choose files to add", "اختر ملفات لإضافتها"),
    "filedialog.choose_draft": ("Choose a draft to check", "اختر مسودة لفحصها"),
    "report.title": ("Contradiction Radar report", "تقرير رادار التناقضات"),
    "report.draft": ("Draft", "المسودة"),
    "report.date": ("Date", "التاريخ"),
    "report.summary": ("Summary", "الملخص"),
    "report.none": ("No conflicts found.", "لم يُعثر على تناقضات."),
    "report.footer": ("Generated offline by {app}. Always confirm flagged figures in their sources.",
                      "أُنشئ دون إنترنت بواسطة {app}. تحقّق دائماً من الأرقام المنبَّه عليها في مصادرها."),
    "report.col.type": ("Result", "النتيجة"),
    "report.col.severity": ("Severity", "الشدة"),
    "report.col.concept": ("Topic", "الموضوع"),
    "report.col.draft_location": ("Draft location", "الموضع في المسودة"),
    "report.col.reference": ("Library file", "ملف المكتبة"),
    "report.col.reference_location": ("Location", "الموضع"),
    "report.col.diff": ("Difference %", "الفرق %"),
    "report.col.value": ("Value", "القيمة"),
    "report.col.snippet": ("Text", "النص"),
    # ---------------------------------------------------------------- locations
    "loc.page": ("Page {a}", "صفحة {a}"),
    "loc.line": ("Line {a}", "سطر {a}"),
    "loc.lines": ("Lines {a}–{b}", "الأسطر {a}–{b}"),
    "loc.para": ("Paragraph {a}", "فقرة {a}"),
    "loc.paras": ("Paragraphs {a}–{b}", "الفقرات {a}–{b}"),
    "loc.table": ("Table {a}", "جدول {a}"),
    "loc.table_row": ("Table {a}, row {b}", "جدول {a}، صف {b}"),
    "loc.sheet_row": ("Sheet “{a}”, row {b}", "ورقة «{a}»، صف {b}"),
    "loc.sheet_rows": ("Sheet “{a}”, rows {b}–{c}", "ورقة «{a}»، الصفوف {b}–{c}"),
    "loc.slide": ("Slide {a}", "شريحة {a}"),
    "loc.notes": ("Slide {a} notes", "ملاحظات الشريحة {a}"),
    "loc.row": ("Row {a}", "صف {a}"),
    "loc.rows": ("Rows {a}–{b}", "الصفوف {a}–{b}"),
}


def set_language(lang: str) -> None:
    global _lang
    _lang = "ar" if lang == "ar" else "en"


def language() -> str:
    return _lang


def is_rtl() -> bool:
    return _lang == "ar"


def tr(key: str, **kw) -> str:
    if kw.get("n") in (1, "1") and f"{key}.one" in S:
        key = f"{key}.one"
    pair = S.get(key)
    if pair is None:
        text = key
    else:
        text = pair[1] if _lang == "ar" else pair[0]
    if kw:
        try:
            text = text.format(**kw)
        except (KeyError, IndexError, ValueError):
            pass
    return text


def format_location(loc: str) -> str:
    parts = loc.split("|") if loc else []
    if not parts:
        return ""
    k = parts[0]
    try:
        if k == "page":
            return tr("loc.page", a=parts[1])
        if k == "line":
            return tr("loc.line", a=parts[1])
        if k == "lines":
            return tr("loc.lines", a=parts[1], b=parts[2])
        if k == "para":
            return tr("loc.para", a=parts[1])
        if k == "paras":
            return tr("loc.paras", a=parts[1], b=parts[2])
        if k == "table" and len(parts) >= 4:
            return tr("loc.table_row", a=parts[1], b=parts[3])
        if k == "table":
            return tr("loc.table", a=parts[1])
        if k == "sheet" and len(parts) >= 5 and parts[2] == "rows":
            return tr("loc.sheet_rows", a=parts[1], b=parts[3], c=parts[4])
        if k == "sheet" and len(parts) >= 4:
            return tr("loc.sheet_row", a=parts[1], b=parts[3])
        if k == "slide":
            return tr("loc.slide", a=parts[1])
        if k == "notes":
            return tr("loc.notes", a=parts[1])
        if k == "row":
            return tr("loc.row", a=parts[1])
        if k == "rows":
            return tr("loc.rows", a=parts[1], b=parts[2])
    except IndexError:
        pass
    return loc.replace("|", " ")


def describe_status(status: str, message: str) -> Tuple[str, str]:
    """(short label, explanation) for a document status."""
    label = tr(f"status.{status}") if f"status.{status}" in S else status
    reason_key = (message or "").split(":")[0]
    if reason_key.startswith("pages_skipped"):
        return label, ""
    explanation = tr(f"reason.{reason_key}") if f"reason.{reason_key}" in S else (message or "")
    return label, explanation


def resolve_language(setting: str) -> str:
    if setting in ("en", "ar"):
        return setting
    try:
        from PySide6.QtCore import QLocale

        return "ar" if QLocale.system().language() == QLocale.Arabic else "en"
    except Exception:
        return "en"
