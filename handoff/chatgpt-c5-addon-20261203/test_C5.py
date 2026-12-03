"""Compare fixed replay, new trace, and previously generated M20 output."""
import csv
from pathlib import Path
import unittest

from C5 import output_row

ROOT = Path(__file__).resolve().parents[1]


def read(folder):
    with (ROOT / folder / "C5_Annual.csv").open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


class C5Test(unittest.TestCase):
    def test_all_fixed_and_trace_columns(self):
        fixed, replay = read("c5-run"), read("c5-raw-run")
        self.assertEqual(len(fixed), 720)
        self.assertEqual(len({(r["condition"], r["path"], r["policy"]) for r in fixed}), 24)
        self.assertEqual(sum(r["policy"] != "SQ" for r in fixed), 480)
        error = 0.0
        for a, b in zip(fixed, replay, strict=True):
            for k in ("condition", "path", "year", "policy"):
                self.assertEqual(a[k], b[k])
            for k in a.keys() - {"condition", "path", "year", "policy", "source"}:
                error = max(error, abs(float(a[k]) - float(b[k])))
        self.assertLessEqual(error, 1e-9)
        print(f"Maximum numeric difference (720 rows): {error:.3g}")

    def test_capacity_and_binding(self):
        r = output_row(("C", "P", 2055, "F"), 8, 7, 10, 8, 2, [1, 0, 0, 0, 0], 1e-9, "test")
        self.assertEqual((r["headroom"], r["potential"], r["binding"]), (-2, 8, 1))
        with self.assertRaisesRegex(ValueError, "Capacity identity"):
            output_row(("C", "P", 2055, "F"), 8, 7, 10, 8, 1, [1, 0, 0, 0, 0], 1e-9, "test")

    def test_m20_missing_components_remain_empty(self):
        rows = read("c5-m20-run")
        self.assertEqual(len(rows), 270)
        self.assertTrue(all(r["demand_C"] == "" for r in rows if r["policy"] != "SQ"))
        statuses = sum(r["binding"] != "" for r in rows)
        self.assertGreater(statuses, 0)
        self.assertLess(statuses, len(rows))
        print(f"M20 rows with matched capacity quantities: {statuses}/270")

    def test_html_contains_all_rows(self):
        text = (ROOT / "c5-run/C5_Comparison.html").read_text(encoding="utf-8")
        self.assertEqual(text.count("<tr>"), 721)
        self.assertIn("querySelectorAll('tbody tr')", text)


if __name__ == "__main__":
    unittest.main()
