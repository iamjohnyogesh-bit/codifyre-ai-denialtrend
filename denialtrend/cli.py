"""Command line entry point for denialtrend."""

from __future__ import annotations

import argparse
import datetime as dt
import sys
from typing import Optional, Sequence

from . import __version__, codes
from .render import build_html, render_csv, render_json, render_text
from .trend import TrendError, build_report, parse_date, read_rows

FAIL_LEVELS = ("error", "warning", "never")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="denialtrend",
        description="Show where denial dollars are going, month by month, and what changed.",
    )
    parser.add_argument("denials", nargs="?", help="CSV of denial lines")
    parser.add_argument("--as-of", dest="as_of", metavar="YYYY-MM-DD",
                        help="treat this date as today (default: the real today)")
    parser.add_argument("--alert-pct", type=float, default=25.0, metavar="PCT",
                        help="flag a code whose denied dollars grew by this percent month on month (default: 25)")
    parser.add_argument("--min-dollars", type=float, default=1000.0, metavar="DOLLARS",
                        help="only flag a growing code above this dollar total (default: 1000)")
    parser.add_argument("--format", choices=("text", "json", "csv"), default="text",
                        help="what to print to stdout (default: text)")
    parser.add_argument("--html", metavar="PATH",
                        help="also write a self-contained HTML dashboard to PATH")
    parser.add_argument("--fail-on", choices=FAIL_LEVELS, default="error",
                        help="exit 1 when a finding at this level exists (default: error)")
    parser.add_argument("--list-carcs", action="store_true",
                        help="print the CARC list this tool knows and exit")
    parser.add_argument("--quiet", action="store_true",
                        help="print nothing on success, only the exit code")
    parser.add_argument("--version", action="version", version=f"denialtrend {__version__}")
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.list_carcs:
        for code in sorted(codes.CARC_REASONS, key=int):
            print(f"{code}  {codes.CARC_REASONS[code]}")
        return 0

    if not args.denials:
        parser.print_usage(sys.stderr)
        print("denialtrend: error: a denials CSV is required", file=sys.stderr)
        return 2

    try:
        as_of = parse_date(args.as_of) if args.as_of else dt.date.today()
    except ValueError as exc:
        print(f"denialtrend: error: {exc}", file=sys.stderr)
        return 2

    if args.alert_pct < 0:
        print("denialtrend: error: --alert-pct cannot be negative", file=sys.stderr)
        return 2
    if args.min_dollars < 0:
        print("denialtrend: error: --min-dollars cannot be negative", file=sys.stderr)
        return 2

    try:
        rows = read_rows(args.denials)
    except (OSError, TrendError) as exc:
        print(f"denialtrend: error: {exc}", file=sys.stderr)
        return 2

    report = build_report(rows, as_of=as_of, alert_pct=args.alert_pct, min_dollars=args.min_dollars)
    counts = report.counts()
    findings = report.report_findings()

    if not args.quiet:
        if args.format == "json":
            print(render_json(report))
        elif args.format == "csv":
            sys.stdout.write(render_csv(report))
        else:
            print(render_text(report))

    if args.html:
        try:
            with open(args.html, "w", encoding="utf-8") as handle:
                handle.write(build_html(report, source=args.denials))
        except OSError as exc:
            print(f"denialtrend: error: could not write {args.html}: {exc}", file=sys.stderr)
            return 2
        if not args.quiet:
            print(f"\ndashboard written to {args.html}")

    if args.fail_on == "never":
        return 0
    if args.fail_on == "warning":
        return 1 if (counts.get("error", 0) or counts.get("warning", 0) or findings) else 0
    return 1 if counts.get("error", 0) else 0
