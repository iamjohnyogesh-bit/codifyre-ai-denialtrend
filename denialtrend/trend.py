"""Read denial lines and show where the money is going, month by month."""

from __future__ import annotations

import csv
import datetime as dt
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Sequence, Tuple

from . import codes

ERROR = "error"
WARNING = "warning"
SEVERITIES = (ERROR, WARNING)

REQUIRED_COLUMNS = ("claim_id", "denial_date", "carc", "denied_amount")
KNOWN_COLUMNS = (
    "claim_id", "denial_date", "carc", "group", "payer", "denied_amount",
    "recovered_amount", "status", "note",
)

DATE_FORMATS = ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d", "%m-%d-%Y", "%Y-%m")

RULE_LABEL = {
    "bad_date": "a denial date that will not parse",
    "bad_carc": "a CARC that is not a code",
    "carc_unknown": "a CARC outside the common list",
    "bad_group": "a group code that is not CO, PR, OA or PI",
    "amount_missing": "a denied amount that will not parse",
    "amount_negative": "a negative denied amount",
    "zero_amount": "a denial with no dollars",
    "recovered_gt_denied": "recovered more than was denied",
    "duplicate_row": "the same claim, code and date twice",
    "month_gap": "a month with no denials in the range",
    "trend_alert": "a code whose denied dollars jumped",
}

UP = "up"
DOWN = "down"
FLAT = "flat"


class TrendError(ValueError):
    """Raised when the denial file cannot be read."""


def parse_money(value: str) -> float:
    text = (value or "").strip().replace(",", "").replace("$", "")
    if not text:
        raise ValueError("empty amount")
    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]
    return float(text)


def parse_date(value: str) -> dt.date:
    text = (value or "").strip()
    if not text:
        raise ValueError("empty date")
    for fmt in DATE_FORMATS:
        try:
            parsed = dt.datetime.strptime(text, fmt)
        except ValueError:
            continue
        if fmt == "%Y-%m":
            return parsed.date().replace(day=1)
        return parsed.date()
    raise ValueError(f"unrecognised date {text!r}, use YYYY-MM-DD")


def month_key(day: dt.date) -> str:
    return day.strftime("%Y-%m")


def add_months(month: str, count: int) -> str:
    year, _, number = month.partition("-")
    total = int(year) * 12 + int(number) - 1 + count
    return f"{total // 12:04d}-{total % 12 + 1:02d}"


def month_range(first: str, last: str) -> List[str]:
    months = []
    current = first
    while current <= last:
        months.append(current)
        current = add_months(current, 1)
    return months


@dataclass
class Finding:
    severity: str
    rule: str
    message: str

    def __post_init__(self) -> None:
        if self.severity not in SEVERITIES:
            raise ValueError(f"unknown severity {self.severity!r}")

    @property
    def label(self) -> str:
        return RULE_LABEL.get(self.rule, self.rule)


@dataclass
class Denial:
    row: int
    claim_id: str = ""
    denial_date: Optional[dt.date] = None
    carc: str = ""
    group: str = ""
    payer: str = ""
    denied: Optional[float] = None
    recovered: float = 0.0
    status: str = ""
    note: str = ""
    findings: List[Finding] = field(default_factory=list)

    @property
    def month(self) -> Optional[str]:
        return month_key(self.denial_date) if self.denial_date else None

    @property
    def errors(self) -> List[Finding]:
        return [finding for finding in self.findings if finding.severity == ERROR]

    @property
    def warnings(self) -> List[Finding]:
        return [finding for finding in self.findings if finding.severity == WARNING]

    @property
    def clean(self) -> bool:
        return not self.findings


@dataclass
class MonthStat:
    month: str
    count: int = 0
    denied: float = 0.0
    recovered: float = 0.0

    @property
    def recovery_rate(self) -> float:
        return round(self.recovered / self.denied, 4) if self.denied else 0.0


@dataclass
class CarcStat:
    carc: str
    reason: Optional[str]
    count: int = 0
    denied: float = 0.0
    recovered: float = 0.0
    by_month: Dict[str, float] = field(default_factory=dict)
    trend: str = FLAT
    change_denied: float = 0.0
    change_pct: Optional[float] = None

    @property
    def recovery_rate(self) -> float:
        return round(self.recovered / self.denied, 4) if self.denied else 0.0


@dataclass
class Report:
    as_of: dt.date
    alert_pct: float = 25.0
    min_dollars: float = 1000.0
    denials: List[Denial] = field(default_factory=list)
    problems: List[str] = field(default_factory=list)

    def counts(self) -> Dict[str, int]:
        counts = {severity: 0 for severity in SEVERITIES}
        for denial in self.denials:
            for finding in denial.findings:
                counts[finding.severity] += 1
        return counts

    def by_rule(self) -> List[Tuple[str, str, int]]:
        tally: Counter = Counter()
        severity_of: Dict[str, str] = {}
        for denial in self.denials:
            for finding in denial.findings:
                tally[finding.rule] += 1
                severity_of[finding.rule] = finding.severity
        return sorted((rule, severity_of[rule], count) for rule, count in tally.items())

    def clean_denials(self) -> List[Denial]:
        return [denial for denial in self.denials if denial.clean]

    def denials_with(self, severity: str) -> List[Denial]:
        return [denial for denial in self.denials if any(f.severity == severity for f in denial.findings)]

    def ready(self) -> bool:
        return not any(denial.errors for denial in self.denials)

    def months(self) -> List[MonthStat]:
        stats: Dict[str, MonthStat] = {}
        for denial in self.denials:
            if denial.month is None:
                continue
            stat = stats.setdefault(denial.month, MonthStat(denial.month))
            stat.count += 1
            stat.denied += denial.denied or 0.0
            stat.recovered += denial.recovered
        for stat in stats.values():
            stat.denied = round(stat.denied, 2)
            stat.recovered = round(stat.recovered, 2)
        return [stats[key] for key in sorted(stats)]

    def missing_months(self) -> List[str]:
        months = [stat.month for stat in self.months()]
        if len(months) < 2:
            return []
        present = set(months)
        return [month for month in month_range(months[0], months[-1]) if month not in present]

    def carc_stats(self) -> List[CarcStat]:
        stats: Dict[str, CarcStat] = {}
        for denial in self.denials:
            code = denial.carc or "(none)"
            stat = stats.setdefault(code, CarcStat(code, codes.carc_reason(code)))
            stat.count += 1
            stat.denied += denial.denied or 0.0
            stat.recovered += denial.recovered
            if denial.month:
                stat.by_month[denial.month] = round(stat.by_month.get(denial.month, 0.0) + (denial.denied or 0.0), 2)
        months = [stat.month for stat in self.months()]
        latest = months[-1] if months else None
        previous = add_months(latest, -1) if latest else None
        for stat in stats.values():
            stat.denied = round(stat.denied, 2)
            stat.recovered = round(stat.recovered, 2)
            if latest and previous:
                now = stat.by_month.get(latest, 0.0)
                before = stat.by_month.get(previous, 0.0)
                stat.change_denied = round(now - before, 2)
                if before > 0:
                    stat.change_pct = round((now - before) / before, 4)
                elif now > 0:
                    stat.change_pct = None
                if stat.change_denied > 0 and stat.change_pct is not None and stat.change_pct >= self.alert_pct / 100.0:
                    stat.trend = UP
                elif stat.change_denied > 0 and stat.change_pct is None:
                    stat.trend = UP
                elif stat.change_denied < 0:
                    stat.trend = DOWN
        return sorted(stats.values(), key=lambda stat: (-stat.denied, stat.carc))

    def total_denied(self) -> float:
        return round(sum(denial.denied for denial in self.denials if denial.denied is not None), 2)

    def total_recovered(self) -> float:
        return round(sum(denial.recovered for denial in self.denials), 2)

    def recovery_rate(self) -> float:
        denied = self.total_denied()
        return round(self.total_recovered() / denied, 4) if denied else 0.0

    def sorted_denials(self) -> List[Denial]:
        return sorted(self.denials, key=lambda denial: (-len(denial.errors), -len(denial.warnings), denial.row))

    def report_findings(self) -> List[Finding]:
        findings: List[Finding] = []
        missing = self.missing_months()
        if missing:
            findings.append(Finding(
                WARNING, "month_gap",
                f"no denials in {', '.join(missing)} between the first and last month on the file",
            ))
        for stat in self.carc_stats():
            if stat.trend == UP and stat.denied >= self.min_dollars:
                change = (f"{stat.change_pct * 100:,.0f}%" if stat.change_pct is not None
                          else "new this month")
                findings.append(Finding(
                    WARNING, "trend_alert",
                    f"CARC {stat.carc} ({stat.reason or 'unknown code'}) denied dollars moved {change} "
                    f"month on month, {stat.change_denied:,.2f} more, {stat.denied:,.2f} in total",
                ))
        return findings


def build_denial(row: Dict[str, str], index: int) -> Denial:
    denial = Denial(row=index)
    findings = denial.findings

    denial.claim_id = (row.get("claim_id") or "").strip()
    denial.carc = (row.get("carc") or "").strip().upper()
    denial.group = (row.get("group") or "").strip().upper()
    denial.payer = (row.get("payer") or "").strip()
    denial.status = (row.get("status") or "").strip().lower()
    denial.note = (row.get("note") or "").strip()

    date_raw = (row.get("denial_date") or "").strip()
    try:
        denial.denial_date = parse_date(date_raw)
    except ValueError:
        findings.append(Finding(ERROR, "bad_date", f"denial date {date_raw!r} is not a date"))

    if not denial.carc:
        findings.append(Finding(ERROR, "bad_carc", "no CARC"))
    elif not denial.carc.isdigit():
        findings.append(Finding(ERROR, "bad_carc", f"CARC {denial.carc!r} is not a number"))
    elif codes.carc_reason(denial.carc) is None:
        findings.append(Finding(WARNING, "carc_unknown",
                                f"CARC {denial.carc} is outside the common list; it still counts in the totals"))

    if denial.group and not codes.is_known_group(denial.group):
        findings.append(Finding(WARNING, "bad_group",
                                f"group code {denial.group!r} is not one of {', '.join(codes.GROUP_CODES)}"))

    amount_raw = (row.get("denied_amount") or "").strip()
    if not amount_raw:
        findings.append(Finding(ERROR, "amount_missing", "no denied amount"))
    else:
        try:
            denial.denied = parse_money(amount_raw)
        except ValueError:
            findings.append(Finding(ERROR, "amount_missing", f"denied amount {amount_raw!r} is not a number"))
    if denial.denied is not None:
        if denial.denied < 0:
            findings.append(Finding(ERROR, "amount_negative", f"denied amount is negative ({denial.denied:,.2f})"))
        elif denial.denied == 0:
            findings.append(Finding(WARNING, "zero_amount", "the denial has no dollars on it"))

    recovered_raw = (row.get("recovered_amount") or "").strip()
    if recovered_raw:
        try:
            denial.recovered = parse_money(recovered_raw)
        except ValueError:
            findings.append(Finding(ERROR, "amount_missing", f"recovered amount {recovered_raw!r} is not a number"))
        if denial.denied is not None and denial.denied > 0 and denial.recovered > denial.denied:
            findings.append(Finding(
                ERROR, "recovered_gt_denied",
                f"recovered {denial.recovered:,.2f} is more than the {denial.denied:,.2f} denied",
            ))
    return denial


def _duplicates(report: Report) -> None:
    seen: Counter = Counter()
    for denial in report.denials:
        key = (denial.claim_id, denial.carc, denial.denial_date)
        seen[key] += 1
        if seen[key] > 1:
            denial.findings.append(Finding(
                WARNING, "duplicate_row",
                f"claim {denial.claim_id} with CARC {denial.carc} on the same date appears again",
            ))


def read_rows(path: str) -> List[Dict[str, str]]:
    with open(path, "r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise TrendError(f"{path} is empty")
        names = [name.strip().lower() for name in reader.fieldnames]
        missing = [name for name in REQUIRED_COLUMNS if name not in names]
        if missing:
            raise TrendError(
                f"{path} is missing column(s): {', '.join(missing)}. "
                f"Needed at least: {', '.join(REQUIRED_COLUMNS)}. Useful: {', '.join(KNOWN_COLUMNS)}"
            )
        rows = []
        for raw in reader:
            row = {}
            for key, value in raw.items():
                if isinstance(value, list):
                    value = " ".join(part for part in value if part)
                row[(key or "").strip().lower()] = value or ""
            if not any(value.strip() for value in row.values()):
                continue
            rows.append(row)
        return rows


def build_report(
    rows: Sequence[Dict[str, str]],
    as_of: Optional[dt.date] = None,
    alert_pct: float = 25.0,
    min_dollars: float = 1000.0,
) -> Report:
    report = Report(as_of=as_of or dt.date.today(), alert_pct=alert_pct, min_dollars=min_dollars)
    for index, row in enumerate(rows, start=2):
        if not (row.get("claim_id") or "").strip() and not (row.get("denied_amount") or "").strip():
            report.problems.append(f"row {index}: no claim id and no amount")
            continue
        report.denials.append(build_denial(row, index))
    _duplicates(report)
    return report
