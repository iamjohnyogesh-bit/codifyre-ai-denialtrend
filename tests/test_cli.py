"""Command line behaviour, exit codes and the example file."""

from __future__ import annotations

import contextlib
import csv
import datetime as dt
import io
import json
import os
import pathlib
import sys
import tempfile
import unittest

from denialtrend import __version__, codes
from denialtrend.cli import build_parser, main
from denialtrend.trend import build_report

HEADER = ["claim_id", "denial_date", "carc", "group", "payer", "denied_amount",
          "recovered_amount", "status", "note"]
CLEAN = ["D1", "2027-01-05", "45", "CO", "Aetna", "1200.00", "0", "open", ""]
BAD = ["D2", "not a date", "AB", "ZZ", "Aetna", "-75.00", "0", "open", ""]
WARN = ["D3", "2027-01-06", "999", "CO", "Aetna", "500.00", "0", "open", ""]


class CliCase(unittest.TestCase):
    def write(self, rows):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="")
        writer = csv.writer(handle)
        writer.writerow(HEADER)
        writer.writerows(rows)
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        return handle.name

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(args))
        return code, out.getvalue(), err.getvalue()


class ParserTests(unittest.TestCase):
    def test_defaults(self):
        args = build_parser().parse_args(["d.csv"])
        self.assertEqual(args.format, "text")
        self.assertEqual(args.alert_pct, 25.0)
        self.assertEqual(args.min_dollars, 1000.0)
        self.assertEqual(args.fail_on, "error")

    def test_version_flag(self):
        with self.assertRaises(SystemExit) as caught, contextlib.redirect_stdout(io.StringIO()):
            build_parser().parse_args(["--version"])
        self.assertEqual(caught.exception.code, 0)


class ExitCodeTests(CliCase):
    def test_clean_exits_zero(self):
        code, out, _ = self.run_cli(self.write([CLEAN]), "--as-of", "2027-01-01")
        self.assertEqual(code, 0)
        self.assertIn("the file reads clean", out)

    def test_error_exits_one(self):
        self.assertEqual(self.run_cli(self.write([BAD]), "--as-of", "2027-01-01")[0], 1)

    def test_unknown_carc_warning_exits_zero_by_default(self):
        self.assertEqual(self.run_cli(self.write([WARN]), "--as-of", "2027-01-01")[0], 0)

    def test_fail_on_warning_exits_one(self):
        self.assertEqual(self.run_cli(self.write([WARN]), "--as-of", "2027-01-01", "--fail-on", "warning")[0], 1)

    def test_fail_on_never_exits_zero(self):
        self.assertEqual(self.run_cli(self.write([BAD]), "--as-of", "2027-01-01", "--fail-on", "never")[0], 0)

    def test_missing_file_exits_two(self):
        code, _, err = self.run_cli("/nope/missing.csv")
        self.assertEqual(code, 2)
        self.assertIn("denialtrend: error:", err)

    def test_no_argument_exits_two(self):
        code, _, err = self.run_cli()
        self.assertEqual(code, 2)
        self.assertIn("denials CSV is required", err)

    def test_bad_as_of_exits_two(self):
        code, _, err = self.run_cli(self.write([CLEAN]), "--as-of", "yesterday")
        self.assertEqual(code, 2)
        self.assertIn("unrecognised date", err)

    def test_negative_alert_pct_exits_two(self):
        code, _, err = self.run_cli(self.write([CLEAN]), "--alert-pct", "-5")
        self.assertEqual(code, 2)
        self.assertIn("cannot be negative", err)

    def test_negative_min_dollars_exits_two(self):
        code, _, err = self.run_cli(self.write([CLEAN]), "--min-dollars", "-1")
        self.assertEqual(code, 2)
        self.assertIn("cannot be negative", err)

    def test_missing_column_exits_two(self):
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, encoding="utf-8", newline="")
        handle.write("claim_id,denied_amount\nD1,1200\n")
        handle.close()
        self.addCleanup(os.unlink, handle.name)
        code, _, err = self.run_cli(handle.name)
        self.assertEqual(code, 2)
        self.assertIn("missing column", err)


class OutputTests(CliCase):
    def test_json_parses(self):
        code, out, _ = self.run_cli(self.write([BAD]), "--as-of", "2027-01-01", "--format", "json")
        self.assertEqual(code, 1)
        self.assertEqual(json.loads(out)["totals"]["denials"], 1)

    def test_csv_header(self):
        _, out, _ = self.run_cli(self.write([BAD]), "--as-of", "2027-01-01", "--format", "csv")
        self.assertTrue(out.startswith("row,claim_id,denial_date"))

    def test_quiet_prints_nothing(self):
        _, out, _ = self.run_cli(self.write([BAD]), "--as-of", "2027-01-01", "--quiet")
        self.assertEqual(out, "")

    def test_html_written(self):
        target = pathlib.Path(tempfile.mkdtemp()) / "dashboard.html"
        code, out, _ = self.run_cli(self.write([CLEAN]), "--as-of", "2027-01-01", "--html", str(target))
        self.assertEqual(code, 0)
        self.assertIn("<!DOCTYPE html>", target.read_text(encoding="utf-8"))
        self.assertIn("dashboard written to", out)

    def test_html_failure_exits_two(self):
        code, _, err = self.run_cli(self.write([CLEAN]), "--html", "/nope/dir/dash.html")
        self.assertEqual(code, 2)
        self.assertIn("could not write", err)

    def test_list_carcs(self):
        code, out, _ = self.run_cli("--list-carcs")
        self.assertEqual(code, 0)
        self.assertEqual(len(out.strip().splitlines()), len(codes.CARC_REASONS))

    def test_version_constant_is_semver(self):
        self.assertRegex(__version__, r"^\d+\.\d+\.\d+$")


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.root = pathlib.Path(__file__).resolve().parent.parent

    def test_example_script_writes_a_file_that_loads(self):
        import subprocess

        script = self.root / "examples" / "make_example.py"
        target = self.root / "examples" / "denials.csv"
        result = subprocess.run([sys.executable, str(script)], capture_output=True, text=True, cwd=str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(target.exists())

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = main([str(target), "--as-of", "2027-01-01"])
        text = out.getvalue()
        self.assertEqual(code, 1)
        for phrase in ("month with no denials", "denied dollars jumped", "negative", "more than the"):
            self.assertIn(phrase, text)

    def test_example_covers_every_rule(self):
        sys.path.insert(0, str(self.root / "examples"))
        try:
            import make_example
        finally:
            sys.path.pop(0)
        from denialtrend.trend import RULE_LABEL

        columns = [name.lower() for name in make_example.COLUMNS]
        rows = [dict(zip(columns, values)) for values in make_example.ROWS]
        report = build_report(rows, as_of=dt.date(2027, 1, 1))
        fired = {rule for rule, _, _ in report.by_rule()}
        fired |= {finding.rule for finding in report.report_findings()}
        self.assertEqual(set(RULE_LABEL) - fired, set())


if __name__ == "__main__":
    unittest.main()
