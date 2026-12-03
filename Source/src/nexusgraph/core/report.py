"""Export radar results and metric tables (HTML, Markdown, CSV)."""
from __future__ import annotations

import csv
import html
import io
import os
import tempfile
from pathlib import Path
from datetime import datetime
from typing import Callable, List, Sequence

from .models import MetricGroup, RadarResult
from .units import format_value

Tr = Callable[..., str]
Loc = Callable[[str], str]


def save_text(path: str, content: str) -> None:
    """Replace an export only after the complete file has been written."""
    fd, temporary = tempfile.mkstemp(dir=Path(path).parent, prefix=".nexusgraph-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as out:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def _val(text: str, value: float, unit: str) -> str:
    """Display form of a value: as written in the document (unit included) when known."""
    if text:
        return text
    return f"{format_value(value)} {unit}".strip()


def radar_markdown(rr: RadarResult, tr: Tr, loc: Loc, app: str) -> str:
    out: List[str] = [f"# {tr('report.title')}", ""]
    out.append(f"- **{tr('report.draft')}:** {rr.draft_name}")
    out.append(f"- **{tr('report.date')}:** {datetime.now():%Y-%m-%d %H:%M}")
    out.append(f"- **{tr('report.summary')}:** {tr('radar.summary', conflicts=len(rr.conflicts), confirmed=len(rr.confirmed), new=len(rr.new_values))}")
    out.append("")
    out.append(f"## {tr('radar.tab.conflicts')} ({len(rr.conflicts)})")
    out.append("")
    if not rr.conflicts:
        out.append(tr("report.none"))
    for i, a in enumerate(rr.conflicts, 1):
        out.append(f"{i}. **{a.concept}** — {tr('severity.' + a.severity)} · Δ {a.diff_percent:g}%")
        out.append(f"   - {tr('radar.draft')}: {_val(a.draft_value_text, a.draft_value, a.draft_unit)} ({loc(a.draft_location)}) — “{a.draft_snippet}”")
        out.append(f"   - {tr('radar.library')}: {_val(a.existing_value_text, a.existing_value, a.existing_unit)} — {a.existing_doc}, {loc(a.existing_location)} — “{a.existing_snippet}”")
    out.append("")
    out.append(f"## {tr('radar.tab.confirmed')} ({len(rr.confirmed)})")
    out.append("")
    for a in rr.confirmed:
        out.append(f"- **{a.concept}**: {_val(a.draft_value_text, a.draft_value, a.draft_unit)} — {a.existing_doc}, {loc(a.existing_location)}")
    out.append("")
    out.append(f"## {tr('radar.tab.new')} ({len(rr.new_values)})")
    out.append("")
    for c in rr.new_values:
        out.append(f"- **{c.concept}**: {_val(c.value_text, c.value, c.unit)} ({loc(c.location)})")
    out.append("")
    out.append(f"_{tr('report.footer', app=app)}_")
    return "\n".join(out) + "\n"


def radar_csv(rr: RadarResult, tr: Tr, loc: Loc) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([tr("report.col.type"), tr("report.col.severity"), tr("report.col.concept"), tr("radar.draft"),
                tr("report.col.draft_location"), tr("radar.library"), tr("report.col.reference"),
                tr("report.col.reference_location"), tr("report.col.diff")])
    for a in rr.conflicts:
        w.writerow([tr("radar.tab.conflicts"), tr("severity." + a.severity), a.concept,
                    _val(a.draft_value_text, a.draft_value, a.draft_unit), loc(a.draft_location),
                    _val(a.existing_value_text, a.existing_value, a.existing_unit), a.existing_doc,
                    loc(a.existing_location), f"{a.diff_percent:g}"])
    for a in rr.confirmed:
        w.writerow([tr("radar.tab.confirmed"), "", a.concept, _val(a.draft_value_text, a.draft_value, a.draft_unit),
                    loc(a.draft_location), _val(a.existing_value_text, a.existing_value, a.existing_unit),
                    a.existing_doc, loc(a.existing_location), f"{a.diff_percent:g}"])
    for c in rr.new_values:
        w.writerow([tr("radar.tab.new"), "", c.concept, _val(c.value_text, c.value, c.unit), loc(c.location), "", "", "", ""])
    return "﻿" + buf.getvalue()  # BOM so spreadsheet apps detect UTF-8 (Arabic)


_CSS = """
body{font-family:'Segoe UI Variable Text','Segoe UI',Tahoma,sans-serif;margin:32px auto;max-width:980px;color:#16202b;
background:#f6f8fa;line-height:1.5;padding:0 20px}
h1{font-size:26px;margin:0 0 4px}h2{font-size:19px;margin:28px 0 10px}
.meta{color:#55657a;margin-bottom:18px}.pill{display:inline-block;padding:2px 10px;border-radius:999px;font-size:12px;
font-weight:600}.HIGH{background:#fde2e1;color:#a4161a}.MEDIUM{background:#fff1d6;color:#8a5300}.LOW{background:#e6eefc;color:#1f4fa8}
.OK{background:#dcf5e8;color:#0d6b3f}.card{background:#fff;border:1px solid #dfe5ec;border-radius:10px;padding:14px 16px;margin:10px 0}
.row{display:flex;gap:16px;flex-wrap:wrap}.col{flex:1;min-width:260px}.lbl{color:#55657a;font-size:12px;text-transform:uppercase;
letter-spacing:.04em}.val{font-size:18px;font-weight:600}.snip{color:#37475a;font-size:13px}.foot{color:#7a8899;font-size:12px;margin-top:30px}
"""


def radar_html(rr: RadarResult, tr: Tr, loc: Loc, app: str, rtl: bool) -> str:
    e = html.escape
    parts = [
        f"<!DOCTYPE html><html lang='{'ar' if rtl else 'en'}' dir='{'rtl' if rtl else 'ltr'}'><head><meta charset='utf-8'>",
        f"<title>{e(tr('report.title'))} — {e(rr.draft_name)}</title><style>{_CSS}</style></head><body>",
        f"<h1>{e(tr('report.title'))}</h1>",
        f"<div class='meta'>{e(tr('report.draft'))}: <b>{e(rr.draft_name)}</b> · {e(tr('report.date'))}: {datetime.now():%Y-%m-%d %H:%M}<br>"
        f"{e(tr('radar.summary', conflicts=len(rr.conflicts), confirmed=len(rr.confirmed), new=len(rr.new_values)))}</div>",
        f"<h2>{e(tr('radar.tab.conflicts'))} ({len(rr.conflicts)})</h2>",
    ]
    if not rr.conflicts:
        parts.append(f"<p>{e(tr('report.none'))}</p>")
    for a in rr.conflicts:
        parts.append(
            f"<div class='card'><span class='pill {a.severity}'>{e(tr('severity.' + a.severity))}</span> "
            f"<b>{e(a.concept)}</b> · Δ {a.diff_percent:g}%<div class='row'>"
            f"<div class='col'><div class='lbl'>{e(tr('radar.draft'))} · {e(loc(a.draft_location))}</div>"
            f"<div class='val'>{e(_val(a.draft_value_text, a.draft_value, a.draft_unit))}</div><div class='snip'>{e(a.draft_snippet)}</div></div>"
            f"<div class='col'><div class='lbl'>{e(tr('radar.library'))} · {e(a.existing_doc)} · {e(loc(a.existing_location))}</div>"
            f"<div class='val'>{e(_val(a.existing_value_text, a.existing_value, a.existing_unit))}</div><div class='snip'>{e(a.existing_snippet)}</div></div>"
            f"</div></div>"
        )
    parts.append(f"<h2>{e(tr('radar.tab.confirmed'))} ({len(rr.confirmed)})</h2>")
    for a in rr.confirmed:
        parts.append(
            f"<div class='card'><span class='pill OK'>{e(tr('severity.OK'))}</span> <b>{e(a.concept)}</b>: "
            f"{e(_val(a.draft_value_text, a.draft_value, a.draft_unit))} — {e(a.existing_doc)}, {e(loc(a.existing_location))}</div>"
        )
    parts.append(f"<h2>{e(tr('radar.tab.new'))} ({len(rr.new_values)})</h2>")
    for c in rr.new_values:
        parts.append(f"<div class='card'><b>{e(c.concept)}</b>: {e(_val(c.value_text, c.value, c.unit))} · {e(loc(c.location))}</div>")
    parts.append(f"<div class='foot'>{e(tr('report.footer', app=app))}</div></body></html>")
    return "".join(parts)


def metrics_csv(groups: Sequence[MetricGroup], tr: Tr, loc: Loc) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow([tr("metrics.col.metric"), tr("metrics.col.status"), tr("metrics.col.spread"), tr("report.col.value"),
                tr("report.col.reference"), tr("report.col.reference_location"), tr("report.col.snippet")])
    for g in groups:
        status = tr("metrics.consistent") if g.consistent else tr("metrics.varies")
        for o in g.occurrences:
            w.writerow([g.label, status, f"{g.spread_percent:g}", _val(o.value_text, o.value, o.unit), o.doc_name,
                        loc(o.location), o.snippet])
    return "﻿" + buf.getvalue()
