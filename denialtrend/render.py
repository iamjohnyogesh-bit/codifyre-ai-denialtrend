"""Render the denial trend as text, JSON, CSV or a dashboard."""

from __future__ import annotations

import csv
import datetime as dt
import html
import io
import json
from typing import Optional, Sequence

from . import __version__
from .trend import DOWN, ERROR, FLAT, UP, WARNING, CarcStat, Denial, MonthStat, Report

THEME_CSS = """/* ---- Codifyre AI · craft pass ---------------------------------------------
   Light-first craft layer. Off-white canvas, flat white surfaces with no
   border and no shadow (separation is the surface step alone), one accent,
   Geist type with tracking that tightens as size grows, a 4/8/16/24/32/48
   spacing rhythm, pill controls, tabular numerals, visible focus.
   Codifyre name, logo and data stay as they are; only the craft changes.
   Appended after each dashboard's own CSS so it wins on equal specificity.
   -------------------------------------------------------------------------- */
:root{
  color-scheme:light;
  --canvas:#f6f6f4; --surface:#ffffff; --fill:#f0f0ee;
  --text:#0e0e0e; --secondary:#6b6b6b; --border:#e4e4e2;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.18);
  --ok:#1a7f37; --warn:#9a6700; --bad:#c02b1d;
  /* aliases: the dashboard CSS and markup already speak these names */
  --bg:var(--canvas); --panel:var(--surface); --panel2:var(--fill); --panel-2:var(--fill);
  --border-subtle:var(--border); --muted:var(--secondary);
  --high:#c02b1d; --medium:#9a6700; --low:#6b6b6b;
  --brand:var(--accent); --brand-2:var(--accent);
  --radius-card:24px; --radius-pill:999px; --radius-sm:12px;
  --space-1:4px; --space-2:8px; --space-3:16px; --space-4:24px; --space-5:32px; --space-6:48px;
  --shadow:none;
  --font-sans:"Geist",-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;
  --font-mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
}
body.dark{
  color-scheme:dark;
  --canvas:#0e0e0e; --surface:#161616; --fill:#1e1e1c;
  --text:#f6f6f4; --secondary:#9b9b96; --border:#2a2a28;
  --accent:#fece00; --accent-ink:#0e0e0e; --accent-soft:rgba(254,206,0,.2);
  --ok:#5fbf7a; --warn:#e0b341; --bad:#f2726a;
  --high:#f2726a; --medium:#e0b341; --low:#9b9b96;
  --shadow:none;
}
html,body{background:var(--canvas);}
body{
  font-family:var(--font-sans); font-size:16px; line-height:24px; letter-spacing:-.16px;
  color:var(--text); -webkit-font-smoothing:antialiased; text-rendering:optimizeLegibility;
  transition:background-color .2s ease,color .2s ease;
}
.wrap{max-width:1200px; margin:0 auto; padding:0 20px 96px;}
/* top bar: one hairline, generous air */
.topbar{display:flex; align-items:center; gap:12px; padding:28px 0 24px; border-bottom:1px solid var(--border); margin-bottom:48px;}
.brand{gap:12px;}
.logo{width:36px; height:36px; border-radius:12px; background:var(--accent); color:var(--accent-ink);
  font-size:16px; font-weight:600; letter-spacing:-.03em; box-shadow:none;}
.brand-name{font-size:16px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
.brand-sub{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px;}
/* controls: pill, quiet hover, visible focus */
.toggle,.btn,button.toggle{
  border:1px solid var(--border); background:var(--surface); color:var(--text);
  border-radius:var(--radius-pill); padding:8px 16px; font-size:14px; line-height:20px;
  font-weight:500; letter-spacing:-.14px; font-family:inherit; cursor:pointer;
  transition:background-color .18s ease,border-color .18s ease,color .18s ease;
}
.toggle:hover,.btn:hover{background:var(--fill); border-color:var(--border);}
:focus-visible{outline:2px solid var(--accent); outline-offset:2px; border-radius:12px;}
/* display and section type: weight 500, tracking tightens with size */
h1{font-size:clamp(2rem,4.4vw,3.25rem); line-height:1.05; font-weight:500; letter-spacing:-.04em; margin:0 0 12px;}
.sub{color:var(--secondary); font-size:16px; line-height:24px; letter-spacing:-.16px; margin:0 0 32px; font-variant-numeric:tabular-nums;}
section{margin-bottom:48px;}
section>h2,section h2{font-size:1.5rem; line-height:1.15; font-weight:500; letter-spacing:-.03em;
  text-transform:none; color:var(--text); margin:0 0 20px;}
h3{font-size:17px; line-height:24px; font-weight:500; letter-spacing:-.03em;}
a{color:inherit; text-decoration:underline; text-underline-offset:3px; text-decoration-thickness:1px;
  text-decoration-color:var(--border);}
a:hover{text-decoration-color:var(--text);}
/* stat cards: flat white on off-white, no border, no shadow */
.grid{display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:16px; margin-bottom:48px;}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr));}}
.card,.panel,.group,.issue,.day,.stat{
  background:var(--surface); border:none; border-radius:var(--radius-card); box-shadow:none;
}
.card{padding:24px 24px 22px;}
.card .k{font-size:11px; line-height:16px; font-weight:600; text-transform:uppercase; letter-spacing:.09em; color:var(--secondary);}
.card .v{font-size:2rem; line-height:1.1; font-weight:500; letter-spacing:-.03em; margin:12px 0 4px; font-variant-numeric:tabular-nums;}
.card .n{font-size:13px; line-height:20px; color:var(--secondary); letter-spacing:-.13px; overflow-wrap:anywhere;}
/* panels */
.panel{overflow:hidden; margin-bottom:16px;}
.panel h3{margin:0; padding:20px 24px; background:transparent; border-bottom:1px solid var(--border);
  display:flex; gap:12px; align-items:center; flex-wrap:wrap;}
.panel h3 .muted{color:var(--secondary); font-weight:400; font-size:13px; line-height:20px; letter-spacing:-.13px;}
/* tables: hairline rows, tabular figures, no vertical rules */
table{width:100%; border-collapse:collapse; font-size:14px; line-height:22px;}
th,td{text-align:left; padding:12px 24px; border-bottom:1px solid var(--border); white-space:nowrap;
  font-variant-numeric:tabular-nums;}
th{background:transparent; color:var(--secondary); font-size:11px; line-height:16px; font-weight:600;
  text-transform:uppercase; letter-spacing:.09em; border-bottom:1px solid var(--border);}
tbody tr{transition:background-color .15s ease;}
tbody tr:hover td{background:var(--fill);}
tbody tr:last-child td{border-bottom:none;}
.mono,code,pre{font-family:var(--font-mono);}
td.mono{font-size:13px; letter-spacing:-.1px;}
.note{padding:12px 24px; color:var(--secondary); font-size:13px; line-height:20px; letter-spacing:-.13px;
  border-top:1px solid var(--border);}
.panel>.note:first-child{border-top:none;}
.sample{border-top:1px solid var(--border);}
/* pills */
.tag,.badge,.chip{display:inline-flex; align-items:center; height:22px; padding:0 10px;
  border-radius:var(--radius-pill); border:none; background:var(--fill); color:var(--text);
  font-size:11px; line-height:16px; font-weight:500; letter-spacing:.02em; text-transform:none;}
.tag.pk{background:var(--accent); color:var(--accent-ink); font-weight:600; letter-spacing:.04em;}
.badge.high{background:rgba(192,43,29,.12); color:var(--high);}
.badge.medium{background:rgba(154,103,0,.12); color:var(--medium);}
.badge.low{background:var(--fill); color:var(--secondary);}
.chip{background:var(--fill); color:var(--text);}
.null{color:var(--secondary); font-style:normal;}
.scroll{overflow-x:auto;}
.track,.bar,.meter{border-radius:var(--radius-pill); background:var(--fill); overflow:hidden;}
.track>i,.bar>i,.meter>i{border-radius:var(--radius-pill);}
footer{border-top:1px solid var(--border); color:var(--secondary); font-size:13px; line-height:20px;
  letter-spacing:-.13px; padding-top:24px; margin-top:8px;}
.empty,.empty-state{color:var(--secondary); padding:24px;}
@media (max-width:640px){
  .wrap{padding:0 16px 64px;}
  .topbar{padding:20px 0 16px; margin-bottom:32px;}
  .grid{grid-template-columns:repeat(2,minmax(0,1fr)); gap:12px; margin-bottom:32px;}
  .card{padding:20px; border-radius:20px;}
  .card .v{font-size:1.65rem; margin:8px 0 2px;}
  .panel{border-radius:20px;}
  .panel h3{padding:16px;}
  th,td{padding:10px 16px;}
  .note{padding:10px 16px;}
  section{margin-bottom:32px;}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important; animation:none !important;}}"""

DASH_CSS = """
*{box-sizing:border-box}
body{margin:0}
.page{max-width:1200px;margin:0 auto;padding:0 20px 96px}
.topbar{display:flex;align-items:center;gap:12px;padding:28px 0 24px;border-bottom:1px solid var(--border);margin-bottom:48px}
.brand{display:flex;align-items:center;gap:12px}
.logo{width:36px;height:36px;border-radius:12px;background:var(--accent);color:var(--accent-ink);display:flex;align-items:center;justify-content:center;font-size:16px;font-weight:600;letter-spacing:-.03em}
.brand-name{font-size:16px;line-height:24px;font-weight:500;letter-spacing:-.03em}
.brand-sub{font-size:13px;line-height:20px;color:var(--secondary);letter-spacing:-.13px}
.spacer{flex:1}
.toggle{border:1px solid var(--border);background:var(--surface);color:var(--text);border-radius:var(--radius-pill);padding:8px 16px;font-size:14px;line-height:20px;font-weight:500;font-family:inherit;cursor:pointer;letter-spacing:-.14px}
.toggle:hover{background:var(--fill)}
h1{font-size:clamp(2rem,4.4vw,3.25rem);line-height:1.05;font-weight:500;letter-spacing:-.04em;margin:0 0 12px}
.sub{color:var(--secondary);font-size:16px;line-height:24px;margin:0 0 32px;font-variant-numeric:tabular-nums}
section{margin-bottom:48px}
section h2{font-size:1.5rem;line-height:1.15;font-weight:500;letter-spacing:-.03em;margin:0 0 20px;display:flex;align-items:center;gap:12px}
.grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin-bottom:48px}
@media (max-width:900px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}
.card{background:var(--surface);border-radius:var(--radius-card);padding:24px 24px 22px}
.card .k{font-size:11px;line-height:16px;font-weight:600;text-transform:uppercase;letter-spacing:.09em;color:var(--secondary)}
.card .v{font-size:2rem;line-height:1.1;font-weight:500;letter-spacing:-.03em;margin:12px 0 4px;font-variant-numeric:tabular-nums}
.card .n{font-size:13px;line-height:20px;color:var(--secondary);letter-spacing:-.13px}
.panel{background:var(--surface);border-radius:var(--radius-card);overflow:hidden;margin-bottom:16px}
.panel h3{margin:0;padding:20px 24px;border-bottom:1px solid var(--border);display:flex;gap:12px;align-items:center;flex-wrap:wrap;font-size:17px;font-weight:500;letter-spacing:-.03em}
.scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px;line-height:22px}
th,td{text-align:left;padding:12px 14px;border-bottom:1px solid var(--border);white-space:nowrap;font-variant-numeric:tabular-nums}
th{color:var(--secondary);font-size:11px;line-height:16px;font-weight:600;text-transform:uppercase;letter-spacing:.09em}
tbody tr:hover td{background:var(--fill)}
tbody tr:last-child td{border-bottom:none}
td.num{text-align:right}
td.cellwrap{white-space:normal;min-width:240px;max-width:340px;line-height:21px;font-size:13px}
.mono{font-family:var(--font-mono);font-size:13px}
.tag{display:inline-flex;align-items:center;height:22px;padding:0 10px;border-radius:var(--radius-pill);background:var(--fill);color:var(--text);font-size:11px;line-height:16px;font-weight:500}
.pill{display:inline-flex;align-items:center;height:22px;padding:0 10px;border-radius:var(--radius-pill);font-size:11px;line-height:16px;font-weight:600;letter-spacing:.02em}
.pill.error{background:rgba(192,43,29,.12);color:var(--bad)}
.pill.warning{background:rgba(154,103,0,.12);color:var(--warn)}
.pill.clean{background:var(--fill);color:var(--secondary)}
.note{padding:12px 24px;color:var(--secondary);font-size:13px;line-height:20px;border-top:1px solid var(--border)}
.panel>.note:first-child{border-top:none}
footer{border-top:1px solid var(--border);color:var(--secondary);font-size:13px;line-height:20px;padding-top:24px;margin-top:8px}
@media (max-width:640px){
  .page{padding:0 16px 64px}.topbar{padding:20px 0 16px;margin-bottom:32px}
  .grid{gap:12px;margin-bottom:32px}.card{padding:20px;border-radius:20px}
  .card .v{font-size:1.65rem;margin:8px 0 2px}.panel{border-radius:20px}
  .panel h3{padding:16px}th,td{padding:10px 16px}.note{padding:10px 16px}
}
@media (prefers-reduced-motion:reduce){*{transition:none !important}}
"""

DASH_JS = """
(function(){var KEY='codifyre-denialtrend-theme';var btn=document.getElementById('theme-toggle');
try{if(window.localStorage.getItem(KEY)==='dark'){document.body.classList.add('dark');}}catch(e){}
function label(){btn.textContent=document.body.classList.contains('dark')?'Light mode':'Dark mode';}
label();
btn.addEventListener('click',function(){var dark=document.body.classList.toggle('dark');
try{window.localStorage.setItem(KEY,dark?'dark':'light');}catch(e){}label();});})();
"""








def _esc(value: object) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def money(value: Optional[float]) -> str:
    if value is None:
        return "n/a"
    return f"${value:,.2f}"


def pct(value: float) -> str:
    return f"{value * 100:,.1f}%"


def _label_for(rule: str) -> str:
    from .trend import RULE_LABEL

    return RULE_LABEL.get(rule, rule)


def _trend_word(stat: CarcStat) -> str:
    if stat.trend == UP:
        return "up"
    if stat.trend == DOWN:
        return "down"
    return "flat"


def render_text(report: Report) -> str:
    counts = report.counts()
    count = len(report.denials)
    lines = [f"denialtrend {__version__}  as of {report.as_of.isoformat()}"]
    lines.append(
        f"{count} denial{'' if count == 1 else 's'}, {money(report.total_denied())} denied, "
        f"{money(report.total_recovered())} recovered ({pct(report.recovery_rate())})"
    )
    lines.append(
        f"{counts.get(ERROR, 0)} errors, {counts.get(WARNING, 0)} warnings, "
        f"{len(report.clean_denials())} clean row{'' if len(report.clean_denials()) == 1 else 's'}"
    )
    lines.append("verdict: " + ("the file reads clean" if report.ready() else "fix the errors first"))
    lines.append("")
    lines.append("month      denials     denied   recovered   recovery")
    for stat in report.months():
        lines.append(
            f"{stat.month}  {stat.count:>7}  {money(stat.denied):>10}  "
            f"{money(stat.recovered):>10}  {pct(stat.recovery_rate):>8}"
        )
    if report.carc_stats():
        lines.append("")
        lines.append("top codes by denied dollars")
        for stat in report.carc_stats()[:10]:
            reason = stat.reason or "unknown code"
            lines.append(
                f"  {stat.carc:>4}  {stat.count:>3} line{'' if stat.count == 1 else 's'}  {money(stat.denied):>10}  "
                f"{_trend_word(stat):>4}  {reason}"
            )
    findings = report.report_findings()
    if findings:
        lines.append("")
        lines.append("what changed")
        for finding in findings:
            lines.append(f"  {finding.severity:<7} {finding.label}: {finding.message}")
    for denial in report.sorted_denials():
        if denial.clean:
            continue
        lines.append("")
        lines.append(
            f"row {denial.row}  {denial.claim_id or '-'}  CARC {denial.carc or '-'}  "
            f"{money(denial.denied)}  {denial.denial_date.isoformat() if denial.denial_date else '-'}"
        )
        for finding in denial.findings:
            lines.append(f"  {finding.severity:<7} {finding.label}: {finding.message}")
    if report.problems:
        lines.append("")
        lines.append(f"rows that could not be read ({len(report.problems)})")
        for problem in report.problems:
            lines.append(f"  {problem}")
    return "\n".join(lines)


def render_json(report: Report) -> str:
    counts = report.counts()
    payload = {
        "tool": "denialtrend",
        "version": __version__,
        "as_of": report.as_of.isoformat(),
        "settings": {"alert_pct": report.alert_pct, "min_dollars": report.min_dollars},
        "totals": {
            "denials": len(report.denials),
            "denied": report.total_denied(),
            "recovered": report.total_recovered(),
            "recovery_rate": report.recovery_rate(),
            "errors": counts.get(ERROR, 0),
            "warnings": counts.get(WARNING, 0),
            "clean_rows": len(report.clean_denials()),
            "ready": report.ready(),
        },
        "months": [
            {"month": stat.month, "denials": stat.count, "denied": stat.denied,
             "recovered": stat.recovered, "recovery_rate": stat.recovery_rate}
            for stat in report.months()
        ],
        "missing_months": report.missing_months(),
        "carcs": [
            {
                "carc": stat.carc,
                "reason": stat.reason,
                "count": stat.count,
                "denied": stat.denied,
                "recovered": stat.recovered,
                "recovery_rate": stat.recovery_rate,
                "trend": stat.trend,
                "change_denied": stat.change_denied,
                "change_pct": stat.change_pct,
                "by_month": stat.by_month,
            }
            for stat in report.carc_stats()
        ],
        "report_findings": [
            {"severity": f.severity, "rule": f.rule, "label": f.label, "message": f.message}
            for f in report.report_findings()
        ],
        "by_rule": [{"rule": rule, "severity": severity, "count": count}
                    for rule, severity, count in report.by_rule()],
        "denials": [
            {
                "row": denial.row,
                "claim_id": denial.claim_id,
                "denial_date": denial.denial_date.isoformat() if denial.denial_date else None,
                "month": denial.month,
                "carc": denial.carc,
                "group": denial.group,
                "payer": denial.payer,
                "denied": denial.denied,
                "recovered": denial.recovered,
                "status": denial.status,
                "note": denial.note,
                "findings": [
                    {"severity": f.severity, "rule": f.rule, "label": f.label, "message": f.message}
                    for f in denial.findings
                ],
            }
            for denial in report.sorted_denials()
        ],
        "problems": list(report.problems),
    }
    return json.dumps(payload, indent=2, ensure_ascii=False)


def render_csv(report: Report) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(["row", "claim_id", "denial_date", "month", "carc", "group", "payer",
                     "denied", "recovered", "severity", "rule", "message"])
    for denial in report.sorted_denials():
        base = [
            denial.row, denial.claim_id,
            denial.denial_date.isoformat() if denial.denial_date else "",
            denial.month or "", denial.carc, denial.group, denial.payer,
            "" if denial.denied is None else f"{denial.denied:.2f}",
            f"{denial.recovered:.2f}",
        ]
        if not denial.findings:
            writer.writerow(base + ["", "", ""])
            continue
        for finding in denial.findings:
            writer.writerow(base + [finding.severity, finding.rule, finding.message])
    return buffer.getvalue()


def _table(headers: Sequence[str], rows: Sequence[Sequence[str]], empty: str,
           numeric: Sequence[int] = (), wrapped: Sequence[int] = ()) -> str:
    if not rows:
        return f'<div class="note">{_esc(empty)}</div>'
    head = "".join(f"<th>{_esc(name)}</th>" for name in headers)
    body = []
    for row in rows:
        cells = []
        for index, cell in enumerate(row):
            classes = []
            if index in numeric:
                classes.append("num")
            if index in wrapped:
                classes.append("cellwrap")
            attr = f' class="{" ".join(classes)}"' if classes else ""
            cells.append(f"<td{attr}>{cell}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return (
        '<div class="scroll"><table><thead><tr>' + head + "</tr></thead><tbody>"
        + "".join(body) + "</tbody></table></div>"
    )


def _pill(denial: Denial) -> str:
    if denial.errors:
        return '<span class="pill error">error</span>'
    if denial.warnings:
        return '<span class="pill warning">warning</span>'
    return '<span class="pill clean">clean</span>'


def _bar(value: float, top: float) -> str:
    width = 0 if top <= 0 else max(1, round(value / top * 100))
    return (f'<div style="display:flex;align-items:center;gap:8px;min-width:160px">'
            f'<div style="flex:1;height:6px;border-radius:999px;background:var(--fill);overflow:hidden">'
            f'<div style="width:{width}%;height:6px;border-radius:999px;background:var(--accent)"></div></div>'
            f'<span style="font-size:12px;color:var(--secondary);min-width:36px;text-align:right">{width}%</span></div>')


def build_html(report: Report, source: str = "", generated_at: Optional[dt.datetime] = None) -> str:
    """Self-contained dashboard: light by default, dark with a toggle."""
    stamp = generated_at or dt.datetime.now()
    counts = report.counts()
    cards = [
        ("Denials", str(len(report.denials)), f"{len(report.months())} months on the file"),
        ("Denied", money(report.total_denied()), "dollars denied"),
        ("Recovered", money(report.total_recovered()), f"{pct(report.recovery_rate())} of the denied dollars"),
        ("Verdict", "Reads clean" if report.ready() else "Fix first",
         "no errors found" if report.ready() else f"{len(report.denials_with(ERROR))} rows to fix"),
    ]
    card_html = "".join(
        '<div class="card"><div class="k">' + _esc(k) + '</div><div class="v">' + _esc(v)
        + '</div><div class="n">' + _esc(n) + "</div></div>"
        for k, v, n in cards
    )

    months = report.months()
    top_month = max((stat.denied for stat in months), default=0.0)
    month_rows = [
        [_esc(stat.month), _esc(str(stat.count)), _esc(money(stat.denied)),
         _esc(money(stat.recovered)), _esc(pct(stat.recovery_rate)), _bar(stat.denied, top_month)]
        for stat in months
    ]
    month_panel = (
        '<div class="panel"><h3>Month by month<span class="tag">' + _esc(str(len(month_rows))) + "</span></h3>"
        + _table(["month", "denials", "denied", "recovered", "recovery", "denied dollars"],
                 month_rows, "No dated denials on the file.", numeric=(1, 2, 3, 4))
        + "</div>"
    )

    carc_rows = []
    for stat in report.carc_stats()[:15]:
        change = ("new" if stat.change_pct is None and stat.change_denied > 0
                  else pct(stat.change_pct) if stat.change_pct is not None else "-")
        carc_rows.append([
            f'<span class="mono">{_esc(stat.carc)}</span>',
            _esc(stat.reason or "unknown code"),
            _esc(str(stat.count)),
            _esc(money(stat.denied)),
            _esc(money(stat.recovered)),
            _esc(_trend_word(stat)),
            _esc(f"{stat.change_denied:+,.2f}" if stat.change_denied else "-"),
            _esc(change),
        ])
    carc_panel = (
        '<div class="panel"><h3>Codes by denied dollars<span class="tag">' + _esc(str(len(carc_rows))) + "</span></h3>"
        + _table(["carc", "reason", "lines", "denied", "recovered", "trend", "change", "change %"],
                 carc_rows, "No coded denials on the file.", numeric=(2, 3, 4, 6))
        + '<div class="note">The change column compares the latest month on the file with the month before it. '
        "Trend only turns up when a code grew by more than the alert percentage and is above the dollar floor.</div></div>"
    )

    report_findings = report.report_findings()
    change_panel = ""
    if report_findings:
        items = "".join(
            '<div class="note"><strong>' + _esc(finding.severity) + '</strong> &middot; '
            + _esc(finding.label) + ": " + _esc(finding.message) + "</div>"
            for finding in report_findings
        )
        change_panel = (
            '<section><h2>What changed<span class="tag">' + _esc(str(len(report_findings)))
            + '</span></h2><div class="panel">' + items + "</div></section>"
        )

    row_rows = []
    for denial in report.sorted_denials():
        if denial.clean:
            continue
        detail = " · ".join(f"{finding.label}: {finding.message}" for finding in denial.findings)
        row_rows.append([
            _esc(str(denial.row)),
            f'<span class="mono">{_esc(denial.claim_id or "-")}</span>',
            _esc(denial.denial_date.isoformat() if denial.denial_date else "-"),
            f'<span class="mono">{_esc(denial.carc or "-")}</span>',
            _esc(denial.payer or "-"),
            _esc(money(denial.denied)),
            _pill(denial),
            _esc(detail),
        ])
    row_panel = (
        '<div class="panel"><h3>Rows to fix<span class="tag">' + _esc(str(len(row_rows))) + "</span></h3>"
        + _table(["row", "claim", "date", "carc", "payer", "denied", "status", "what is wrong"],
                 row_rows, "Nothing to fix on this file.", numeric=(5,), wrapped=(7,))
        + "</div>"
    )

    problem_panel = ""
    if report.problems:
        items = "".join('<div class="note">' + _esc(problem) + "</div>" for problem in report.problems)
        problem_panel = (
            '<section><h2>Rows that could not be read<span class="tag">'
            + _esc(str(len(report.problems))) + '</span></h2><div class="panel">' + items + "</div></section>"
        )

    head = (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        '<meta name="color-scheme" content="light dark">\n'
        "<title>denialtrend - denials month by month</title>\n"
        '<link rel="preconnect" href="https://fonts.googleapis.com">\n'
        '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
        '<link href="https://fonts.googleapis.com/css2?family=Geist:wght@400..800&display=swap" rel="stylesheet">\n'
        "<style>" + THEME_CSS + DASH_CSS + "</style>\n</head>\n<body>\n"
    )
    body = (
        '<div class="page">'
        '<div class="topbar"><div class="brand"><div class="logo">C</div>'
        '<div><div class="brand-name">Codifyre AI</div>'
        '<div class="brand-sub">denialtrend ' + _esc(__version__) + "</div></div></div>"
        '<div class="spacer"></div>'
        '<button class="toggle" id="theme-toggle" type="button">Dark mode</button></div>'
        "<h1>Denial trend</h1>"
        '<p class="sub">' + (_esc(source) + " &middot; " if source else "") + "as of "
        + _esc(report.as_of.isoformat()) + " &middot; generated "
        + _esc(stamp.strftime("%Y-%m-%d %H:%M")) + "</p>"
        '<div class="grid">' + card_html + "</div>"
        "<section><h2>Month by month</h2>" + month_panel + "</section>"
        "<section><h2>Where the dollars sit</h2>" + carc_panel + "</section>"
        + change_panel
        + "<section><h2>Rows to fix</h2>" + row_panel + "</section>"
        + problem_panel
        + "<footer>Built by Codifyre AI &middot; denialtrend " + _esc(__version__)
        + " &middot; MIT licensed &middot; the remits decide, not this tool.</footer>"
        "</div>"
    )
    return head + body + "\n<script>" + DASH_JS + "</script>\n</body>\n</html>\n"
