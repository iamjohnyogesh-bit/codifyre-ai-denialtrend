"""Text, JSON, CSV and HTML output."""

from __future__ import annotations

import datetime as dt
import json
import unittest

from denialtrend.render import build_html, money, pct, render_csv, render_json, render_text
from denialtrend.trend import build_report

AS_OF = dt.date(2027, 1, 1)

ROWS = [
    {"claim_id": "D1", "denial_date": "2026-12-04", "carc": "45", "group": "CO", "payer": "Aetna",
     "denied_amount": "1000.00", "recovered_amount": "0"},
    {"claim_id": "D2", "denial_date": "2027-01-05", "carc": "45", "group": "CO", "payer": "Aetna",
     "denied_amount": "2000.00", "recovered_amount": "500.00"},
    {"claim_id": "D3", "denial_date": "2027-01-06", "carc": "16", "group": "CO", "payer": "BCBS",
     "denied_amount": "400.00", "recovered_amount": "0"},
    {"claim_id": "D4", "denial_date": "soon", "carc": "AB", "group": "ZZ", "payer": "BCBS",
     "denied_amount": "-10", "recovered_amount": "0"},
]


def report():
    return build_report([dict(row) for row in ROWS], as_of=AS_OF)


class FormatTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(money(1200.5), "$1,200.50")

    def test_money_none(self):
        self.assertEqual(money(None), "n/a")

    def test_pct(self):
        self.assertEqual(pct(0.0642), "6.4%")


class TextTests(unittest.TestCase):
    def setUp(self):
        self.text = render_text(report())

    def test_header(self):
        self.assertIn("denialtrend", self.text)

    def test_totals(self):
        self.assertIn("4 denials", self.text)
        self.assertIn("$3,390.00 denied", self.text)

    def test_month_table(self):
        self.assertIn("2026-12", self.text)
        self.assertIn("2027-01", self.text)

    def test_top_codes(self):
        self.assertIn("top codes by denied dollars", self.text)

    def test_change_section(self):
        self.assertIn("what changed", self.text)

    def test_rows_to_fix(self):
        self.assertIn("row 5", self.text)

    def test_clean_file_reads_clean(self):
        clean = render_text(build_report([dict(ROWS[0])], as_of=AS_OF))
        self.assertIn("the file reads clean", clean)


class JsonTests(unittest.TestCase):
    def setUp(self):
        self.payload = json.loads(render_json(report()))

    def test_tool(self):
        self.assertEqual(self.payload["tool"], "denialtrend")

    def test_totals(self):
        totals = self.payload["totals"]
        self.assertEqual(totals["denials"], 4)
        self.assertEqual(totals["denied"], 3390.0)
        self.assertEqual(totals["recovered"], 500.0)

    def test_months(self):
        months = [entry["month"] for entry in self.payload["months"]]
        self.assertEqual(months, ["2026-12", "2027-01"])

    def test_carc_entry_shape(self):
        entry = self.payload["carcs"][0]
        for key in ("carc", "count", "denied", "trend", "by_month"):
            self.assertIn(key, entry)

    def test_report_findings_present(self):
        rules = [finding["rule"] for finding in self.payload["report_findings"]]
        self.assertIn("trend_alert", rules)

    def test_settings(self):
        self.assertEqual(self.payload["settings"]["alert_pct"], 25.0)

    def test_stable(self):
        self.assertEqual(render_json(report()), render_json(report()))


class CsvTests(unittest.TestCase):
    def setUp(self):
        self.rows = [line.split(",") for line in render_csv(report()).splitlines()]

    def test_header(self):
        self.assertEqual(self.rows[0][0], "row")
        self.assertIn("recovered", self.rows[0])

    def test_one_row_per_finding_or_line(self):
        self.assertGreaterEqual(len(self.rows) - 1, 4)


class HtmlTests(unittest.TestCase):
    def setUp(self):
        self.html = build_html(report(), source="denials.csv", generated_at=dt.datetime(2027, 1, 1, 21, 50))

    def test_complete_document(self):
        self.assertTrue(self.html.startswith("<!DOCTYPE html>"))
        self.assertIn("</html>", self.html)

    def test_theme_inlined(self):
        self.assertIn("--accent", self.html)

    def test_toggle(self):
        self.assertIn('id="theme-toggle"', self.html)
        self.assertIn("codifyre-denialtrend-theme", self.html)

    def test_cards(self):
        for label in ("Denials", "Denied", "Recovered", "Verdict"):
            self.assertIn(f'<div class="k">{label}</div>', self.html)

    def test_month_bars(self):
        self.assertIn("Month by month", self.html)
        self.assertIn("border-radius:999px", self.html)

    def test_change_section(self):
        self.assertIn("What changed", self.html)

    def test_escaping(self):
        dirty = build_report([{"claim_id": "<script>x</script>", "denial_date": "2027-01-05",
                               "carc": "45", "denied_amount": "not a number"}], as_of=AS_OF)
        html = build_html(dirty)
        self.assertNotIn("<script>x</script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_empty_report(self):
        self.assertIn("No dated denials on the file.", build_html(build_report([], as_of=AS_OF)))


if __name__ == "__main__":
    unittest.main()
