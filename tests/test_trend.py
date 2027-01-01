"""Parsing, month maths, aggregation and the rules."""

from __future__ import annotations

import csv
import datetime as dt
import os
import tempfile
import unittest

from denialtrend.trend import (
    DOWN, ERROR, FLAT, UP, WARNING, TrendError, add_months, build_denial, build_report,
    month_key, month_range, parse_date, parse_money, read_rows,
)

AS_OF = dt.date(2027, 1, 1)

CLEAN = {
    "claim_id": "D1", "denial_date": "2027-01-05", "carc": "45", "group": "CO",
    "payer": "Aetna", "denied_amount": "1200.00", "recovered_amount": "", "status": "open", "note": "",
}


def row(**overrides):
    data = dict(CLEAN)
    data.update(overrides)
    return data


def rules(denial):
    return [finding.rule for finding in denial.findings]


class ParseTests(unittest.TestCase):
    def test_money(self):
        self.assertEqual(parse_money("1200"), 1200.0)

    def test_money_with_symbols(self):
        self.assertEqual(parse_money(" $1,200.50 "), 1200.5)

    def test_money_parentheses(self):
        self.assertEqual(parse_money("(75.00)"), -75.0)

    def test_money_blank_raises(self):
        with self.assertRaises(ValueError):
            parse_money("")

    def test_date_iso(self):
        self.assertEqual(parse_date("2027-01-05"), dt.date(2027, 1, 5))

    def test_date_month_only(self):
        self.assertEqual(parse_date("2026-11"), dt.date(2026, 11, 1))

    def test_date_junk_raises(self):
        with self.assertRaises(ValueError):
            parse_date("soon")


class MonthMathTests(unittest.TestCase):
    def test_month_key(self):
        self.assertEqual(month_key(dt.date(2026, 11, 20)), "2026-11")

    def test_add_months_forward(self):
        self.assertEqual(add_months("2026-11", 2), "2027-01")

    def test_add_months_back(self):
        self.assertEqual(add_months("2027-01", -1), "2026-12")

    def test_add_months_year_rollover(self):
        self.assertEqual(add_months("2026-12", 1), "2027-01")

    def test_month_range(self):
        self.assertEqual(month_range("2026-11", "2027-01"), ["2026-11", "2026-12", "2027-01"])

    def test_month_range_single(self):
        self.assertEqual(month_range("2026-11", "2026-11"), ["2026-11"])


class CleanDenialTests(unittest.TestCase):
    def build(self, **overrides):
        report = build_report([], as_of=AS_OF)
        return build_denial(row(**overrides), 2)

    def test_clean(self):
        denial = self.build()
        self.assertEqual(rules(denial), [])
        self.assertTrue(denial.clean)

    def test_amount_kept(self):
        self.assertEqual(self.build().denied, 1200.0)

    def test_month(self):
        self.assertEqual(self.build().month, "2027-01")

    def test_group_is_uppercased(self):
        self.assertEqual(self.build(group="co").group, "CO")

    def test_status_is_lowercased(self):
        self.assertEqual(self.build(status="OPEN").status, "open")


class RuleTests(unittest.TestCase):
    def build(self, **overrides):
        return build_denial(row(**overrides), 2)

    def test_bad_date_errors(self):
        self.assertIn("bad_date", rules(self.build(denial_date="not a date")))

    def test_missing_carc_errors(self):
        self.assertIn("bad_carc", rules(self.build(carc="")))

    def test_non_numeric_carc_errors(self):
        self.assertIn("bad_carc", rules(self.build(carc="AB")))

    def test_unknown_carc_warns_but_keeps_the_row(self):
        denial = self.build(carc="999")
        self.assertIn("carc_unknown", rules(denial))
        self.assertEqual(denial.denied, 1200.0)

    def test_unknown_group_warns(self):
        self.assertIn("bad_group", rules(self.build(group="ZZ")))

    def test_blank_group_is_quiet(self):
        self.assertNotIn("bad_group", rules(self.build(group="")))

    def test_missing_amount_errors(self):
        self.assertIn("amount_missing", rules(self.build(denied_amount="")))

    def test_unparseable_amount_errors(self):
        self.assertIn("amount_missing", rules(self.build(denied_amount="lots")))

    def test_negative_amount_errors(self):
        self.assertIn("amount_negative", rules(self.build(denied_amount="-75")))

    def test_zero_amount_warns(self):
        self.assertIn("zero_amount", rules(self.build(denied_amount="0")))

    def test_recovered_more_than_denied_errors(self):
        self.assertIn("recovered_gt_denied", rules(self.build(recovered_amount="2000")))

    def test_negative_amount_does_not_also_claim_over_recovery(self):
        self.assertNotIn("recovered_gt_denied", rules(self.build(denied_amount="-75", recovered_amount="0")))

    def test_recovered_equal_is_fine(self):
        self.assertNotIn("recovered_gt_denied", rules(self.build(recovered_amount="1200")))


class ReportTests(unittest.TestCase):
    def build(self, rows=None, **kwargs):
        rows = rows or [
            row(),
            row(claim_id="D2", denial_date="2026-12-04", denied_amount="600.00"),
            row(claim_id="D3", denial_date="2026-12-09", carc="16", denied_amount="400.00", recovered_amount="100.00"),
        ]
        return build_report(rows, as_of=AS_OF, **kwargs)

    def test_denial_count(self):
        self.assertEqual(len(self.build().denials), 3)

    def test_months_are_sorted(self):
        self.assertEqual([stat.month for stat in self.build().months()], ["2026-12", "2027-01"])

    def test_month_totals(self):
        december = self.build().months()[0]
        self.assertEqual(december.count, 2)
        self.assertEqual(december.denied, 1000.0)
        self.assertEqual(december.recovered, 100.0)

    def test_recovery_rate(self):
        self.assertAlmostEqual(self.build().months()[0].recovery_rate, 0.1, places=4)

    def test_total_denied(self):
        self.assertEqual(self.build().total_denied(), 2200.0)

    def test_total_recovered(self):
        self.assertEqual(self.build().total_recovered(), 100.0)

    def test_carc_stats_sorted_by_dollars(self):
        stats = self.build().carc_stats()
        self.assertEqual(stats[0].carc, "45")
        self.assertEqual(stats[0].denied, 1800.0)

    def test_carc_reason_is_filled(self):
        stats = self.build().carc_stats()
        self.assertIsNotNone(stats[0].reason)

    def test_counts(self):
        counts = self.build().counts()
        self.assertEqual(counts[ERROR], 0)
        self.assertEqual(counts[WARNING], 0)

    def test_ready_true(self):
        self.assertTrue(self.build().ready())

    def test_clean_denials(self):
        self.assertEqual(len(self.build().clean_denials()), 3)

    def test_duplicate_row_warns(self):
        report = build_report([row(), row()], as_of=AS_OF)
        self.assertIn("duplicate_row", rules(report.denials[1]))

    def test_missing_month_is_reported(self):
        report = build_report([row(denial_date="2026-11-04"), row(claim_id="D2")], as_of=AS_OF)
        self.assertEqual(report.missing_months(), ["2026-12"])

    def test_missing_month_finding(self):
        report = build_report([row(denial_date="2026-11-04"), row(claim_id="D2")], as_of=AS_OF)
        self.assertIn("month_gap", [f.rule for f in report.report_findings()])

    def test_trend_alert_fires_on_a_big_jump(self):
        report = build_report([
            row(denial_date="2026-12-04", denied_amount="1000.00"),
            row(claim_id="D2", denied_amount="2000.00"),
        ], as_of=AS_OF)
        self.assertEqual(report.carc_stats()[0].trend, UP)
        self.assertIn("trend_alert", [f.rule for f in report.report_findings()])

    def test_trend_quiet_below_the_threshold(self):
        report = build_report([
            row(denial_date="2026-12-04", denied_amount="1000.00"),
            row(claim_id="D2", denied_amount="1050.00"),
        ], as_of=AS_OF)
        self.assertEqual(report.carc_stats()[0].trend, FLAT)

    def test_trend_down(self):
        report = build_report([
            row(denial_date="2026-12-04", denied_amount="2000.00"),
            row(claim_id="D2", denied_amount="500.00"),
        ], as_of=AS_OF)
        self.assertEqual(report.carc_stats()[0].trend, DOWN)

    def test_min_dollars_floor_suppresses_the_alert(self):
        report = build_report([
            row(denial_date="2026-12-04", denied_amount="100.00"),
            row(claim_id="D2", denied_amount="400.00"),
        ], as_of=AS_OF, min_dollars=5000)
        self.assertNotIn("trend_alert", [f.rule for f in report.report_findings()])

    def test_alert_pct_is_configurable(self):
        rows = [
            row(denial_date="2026-12-04", denied_amount="1000.00"),
            row(claim_id="D2", denied_amount="1100.00"),
        ]
        report = build_report(rows, as_of=AS_OF, alert_pct=5)
        self.assertEqual(report.carc_stats()[0].trend, UP)

    def test_row_without_claim_or_amount_is_a_problem(self):
        report = build_report([{"claim_id": "", "denied_amount": ""}], as_of=AS_OF)
        self.assertEqual(len(report.problems), 1)

    def test_empty_report(self):
        report = build_report([], as_of=AS_OF)
        self.assertTrue(report.ready())
        self.assertEqual(report.total_denied(), 0.0)
        self.assertEqual(report.months(), [])


class ReadRowsTests(unittest.TestCase):
    def write(self, text):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="")
        handle.write(text)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def test_reads_and_lowercases(self):
        path = self.write("Claim_ID,Denial_Date,CARC,Denied_Amount\nD1,2027-01-05,45,1200\n")
        rows = read_rows(path)
        self.assertEqual(rows[0]["claim_id"], "D1")

    def test_blank_rows_skipped(self):
        path = self.write("claim_id,denial_date,carc,denied_amount\nD1,2027-01-05,45,1200\n,,,\n")
        self.assertEqual(len(read_rows(path)), 1)

    def test_missing_column_raises(self):
        path = self.write("claim_id,denied_amount\nD1,1200\n")
        with self.assertRaises(TrendError) as caught:
            read_rows(path)
        self.assertIn("carc", str(caught.exception))

    def test_empty_file_raises(self):
        with self.assertRaises(TrendError):
            read_rows(self.write(""))

    def test_bom_is_stripped(self):
        path = self.write("\ufeffclaim_id,denial_date,carc,denied_amount\nD1,2027-01-05,45,1200\n")
        self.assertEqual(read_rows(path)[0]["claim_id"], "D1")

    def test_round_trip_with_writer(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="")
        writer = csv.writer(handle)
        writer.writerow(["claim_id", "denial_date", "carc", "denied_amount"])
        writer.writerow(["D1", "2027-01-05", "45", "1200"])
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        self.assertEqual(len(build_report(read_rows(handle.name), as_of=AS_OF).denials), 1)


if __name__ == "__main__":
    unittest.main()
