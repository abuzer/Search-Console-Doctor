"""Behavioral checks for CSV validation and diagnostic arithmetic."""

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/traffic-drop-diagnosis/scripts/diagnose.py"
spec = importlib.util.spec_from_file_location("diagnose", SCRIPT)
doctor = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = doctor
spec.loader.exec_module(doctor)


class DiagnosisTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name)

    def compare(self, before, after, **kwargs):
        left, right = self.directory / "before.csv", self.directory / "after.csv"
        left.write_text(before, encoding="utf-8")
        right.write_text(after, encoding="utf-8")
        options = dict(before_start="2026-10-01", before_end="2026-10-28",
                       after_start="2026-10-29", after_end="2026-11-25")
        options.update(kwargs)
        return doctor.compare(left, right, **options)

    def test_sample_totals_and_loss_order(self):
        example = ROOT / "examples/traffic-drop"
        report = doctor.compare(example / "before.csv", example / "after.csv",
                                "2026-10-01", "2026-10-28", "2026-10-29", "2026-11-25")
        self.assertEqual(report["before"]["clicks"], 340)
        self.assertEqual(report["after"]["clicks"], 215)
        self.assertEqual(report["change"]["clicks"], -125)
        self.assertAlmostEqual(report["before"]["position"], 3.625)
        self.assertEqual(report["segments"][0]["key"]["page"], "https://example.com/docs")

    def test_ctr_uses_counts_not_supplied_ctr_or_row_average(self):
        data = "Page,Clicks,Impressions,CTR,Position\na,10,100,99%,2\nb,10,1000,99%,5\n"
        report = self.compare(data, data)
        self.assertAlmostEqual(report["before"]["ctr"], 20 / 1100)
        self.assertAlmostEqual(report["before"]["position"], 5200 / 1100)

    def test_arithmetic_components_reconcile_for_different_scenarios(self):
        for old_i, old_c, new_i, new_c in ((100, 10, 200, 10), (200, 10, 100, 10),
                                          (100, 0, 100, 10), (100, 10, 100, 0),
                                          (999, 73, 781, 21)):
            with self.subTest(case=(old_i, old_c, new_i, new_c)):
                before = f"Page,Clicks,Impressions,Position\na,{old_c},{old_i},3\n"
                after = f"Page,Clicks,Impressions,Position\na,{new_c},{new_i},3\n"
                report = self.compare(before, after)
                parts = report["click_change_decomposition"]
                self.assertAlmostEqual(parts["impression_component"] + parts["ctr_component"], new_c - old_c)

    def test_missing_segment_is_export_absence_with_undefined_position(self):
        before = "Query,Clicks,Impressions,Position\na,10,100,3\nb,5,50,2\n"
        after = "Query,Clicks,Impressions,Position\na,10,100,3\nc,5,50,2\n"
        report = self.compare(before, after)
        lost = next(row for row in report["segments"] if row["key"]["query"] == "b")
        self.assertEqual(lost["presence"], "before_only")
        self.assertIsNone(lost["after"]["ctr"])
        self.assertIsNone(lost["change"]["position"])
        json.dumps(report, allow_nan=False)

    def test_zero_baseline_clicks_has_no_relative_percentage(self):
        report = self.compare("Page,Clicks,Impressions,Position\na,0,100,3\n",
                              "Page,Clicks,Impressions,Position\na,10,100,3\n")
        self.assertIsNone(report["change"]["clicks_relative"])

    def test_date_only_exports_compare_totals_without_matching_different_dates(self):
        report = self.compare("Date,Clicks,Impressions,Position\n2026-10-01,10,100,3\n2026-10-02,5,50,4\n",
                              "Date,Clicks,Impressions,Position\n2026-10-03,8,100,3\n2026-10-04,4,50,4\n",
                              before_end="2026-10-02", after_start="2026-10-03", after_end="2026-10-04")
        self.assertEqual(report["change"]["clicks"], -3)
        self.assertEqual(report["segments"], [])
        self.assertTrue(report["sources"]["before"]["date_coverage_verified"])

    def test_multi_dimension_dated_rows_aggregate_by_full_key(self):
        before = "Date,Query,Page,Clicks,Impressions,Position\n2026-10-01,x,a,10,100,3\n2026-10-02,x,a,5,50,3\n2026-10-02,x,b,1,10,8\n"
        after = before.replace("2026-10-01", "2026-10-03").replace("2026-10-02", "2026-10-04")
        report = self.compare(before, after, before_end="2026-10-02", after_start="2026-10-03", after_end="2026-10-04")
        self.assertEqual(len(report["segments"]), 2)
        self.assertEqual(report["before"]["clicks"], 16)

    def test_bom_whitespace_and_quoted_english_thousands(self):
        data = '\ufeff Top pages , Clicks , Impressions , Position \n a ,10,"1,234",3\n'
        self.assertEqual(self.compare(data, data)["before"]["impressions"], 1234)

    def test_rejects_invalid_counts_positions_and_locale(self):
        for clicks, impressions, position in (("-1", "100", "3"), ("NaN", "100", "3"),
                                               ("1.5", "100", "3"), ("101", "100", "3"),
                                               ("10", "100", ""), ("10", "100", "0"),
                                               ("1", '"1,23"', "3"), ("inf", "100", "3")):
            with self.subTest(values=(clicks, impressions, position)):
                data = f"Page,Clicks,Impressions,Position\na,{clicks},{impressions},{position}\n"
                with self.assertRaises(doctor.InputError):
                    self.compare(data, data)

    def test_accepts_zero_impression_row_without_position(self):
        data = "Page,Clicks,Impressions,Position\na,0,0,\nb,10,100,3\n"
        report = self.compare(data, data)
        self.assertEqual(report["before"]["position"], 3)

    def test_rejects_entirely_zero_impression_export(self):
        data = "Page,Clicks,Impressions,Position\na,0,0,\n"
        with self.assertRaises(doctor.InputError):
            self.compare(data, data)

    def test_rejects_duplicate_and_malformed_rows(self):
        for data in (
            "Page,Clicks,Impressions,Position\na,1,100,3\na,1,100,3\n",
            "Page,Clicks,Impressions,Position\na,1,100\n",
            "Page,Clicks,Impressions,Position\na,1,100,3,extra\n",
            "Page,Clicks,Impressions,Position\n,1,100,3\n",
            "Page,Clicks,Impressions,Position\n",
            "Page,Clicks,Impressions,Position,Position\na,1,100,3,3\n",
        ):
            with self.subTest(data=data):
                with self.assertRaises(doctor.InputError):
                    self.compare(data, data)

    def test_rejects_incompatible_schemas(self):
        valid = "Page,Clicks,Impressions,Position\na,10,100,3\n"
        for data in (valid.replace("Page", "Query"), valid.replace("Position", "Rank"),
                     "Page,Clicks,Impressions,Position,Previous clicks\na,10,100,3,20\n"):
            with self.subTest(data=data):
                with self.assertRaises(doctor.InputError):
                    self.compare(valid, data)

    def test_rejects_invalid_periods(self):
        data = "Page,Clicks,Impressions,Position\na,10,100,3\n"
        for overrides in ({"before_end": "2026-10-29"}, {"after_start": "2026-10-28"},
                          {"before_start": "2026-12-01"}, {"after_end": "bad"}):
            with self.subTest(overrides=overrides):
                with self.assertRaises(doctor.InputError):
                    self.compare(data, data, **overrides)

    def test_rejects_missing_or_out_of_range_dates(self):
        before = "Date,Clicks,Impressions,Position\n2026-10-01,10,100,3\n"
        after = before.replace("2026-10-01", "2026-10-03")
        with self.assertRaises(doctor.InputError):
            self.compare(before, after, before_end="2026-10-02", after_start="2026-10-03", after_end="2026-10-04")
        with self.assertRaises(doctor.InputError):
            self.compare(before, after)

    def test_reproducible_hash_changes_with_input(self):
        before = "Page,Clicks,Impressions,Position\na,10,100,3\n"
        after = before.replace("10,", "20,")
        report = self.compare(before, after)
        self.assertNotEqual(report["sources"]["before"]["sha256"], report["sources"]["after"]["sha256"])
        self.assertEqual(report, self.compare(before, after))

    def test_markdown_escapes_data_and_exposes_limits(self):
        data = "Query,Clicks,Impressions,Position\n<script>|x,10,100,3\n"
        after = data.replace(",10,", ",5,")
        output = doctor.markdown(self.compare(data, after))
        self.assertNotIn("<script>", output)
        self.assertIn("&lt;script&gt;\\|x", output)
        self.assertIn("not verified property totals", output)

    def test_cli_json_and_error_exit(self):
        args = [sys.executable, str(SCRIPT), "--before", str(ROOT / "examples/traffic-drop/before.csv"),
                "--after", str(ROOT / "examples/traffic-drop/after.csv"), "--before-start", "2026-10-01",
                "--before-end", "2026-10-28", "--after-start", "2026-10-29", "--after-end", "2026-11-25"]
        result = subprocess.run(args + ["--format", "json"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["change"]["clicks"], -125)
        result = subprocess.run(args + ["--after-start", "2026-10-01"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 2)
        self.assertEqual(result.stdout, "")
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
