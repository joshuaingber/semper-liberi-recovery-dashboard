"""Checks on the suppression rules and the published output.

Run:  python -m unittest pipeline.test_suppression
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path

from pipeline import suppress as sp
from pipeline.aggregate import audit

ROOT = Path(__file__).resolve().parent.parent


class Rules(unittest.TestCase):
    def test_count(self):
        self.assertEqual(sp.count(0), 0)
        self.assertEqual(sp.count(1), "S")
        self.assertEqual(sp.count(10), "S")
        self.assertEqual(sp.count(11), 11)

    def test_rate_hides_small_numerators_and_complements(self):
        self.assertEqual(sp.rate(5, 100), "S")
        self.assertEqual(sp.rate(95, 100), "S")
        self.assertEqual(sp.rate(20, 10), "S")      # denominator under 11
        self.assertEqual(sp.rate(0, 50), 0.0)
        self.assertEqual(sp.rate(25, 50), 50.0)

    def test_vector_complementary(self):
        out = sp.vector([5, 40, 30])
        self.assertEqual(out.count("S"), 2)         # the 5 and the next smallest
        self.assertEqual(out[1], 40)

    def test_table_complementary_rows_and_columns(self):
        raw = [[5, 20, 30], [40, 50, 60], [70, 80, 90]]
        out = sp.table(raw)
        for row in out:
            self.assertNotEqual(sum(v == "S" for v in row), 1)
        for c in range(3):
            self.assertNotEqual(sum(out[r][c] == "S" for r in range(3)), 1)


class PublishedOutput(unittest.TestCase):
    def setUp(self):
        p = ROOT / "pipeline/out/aggregates.json"
        if not p.exists():
            self.skipTest("run python -m pipeline.aggregate first")
        self.agg = json.loads(p.read_text())

    def test_audit_clean(self):
        self.assertEqual(audit(self.agg["tables"]), [])

    def test_no_identifiers_in_site(self):
        docs = ROOT / "docs"
        if not docs.exists():
            self.skipTest("run python build.py first")
        text = "".join(p.read_text(errors="ignore") for p in docs.rglob("*")
                       if p.suffix in (".html", ".json", ".csv"))
        self.assertIsNone(re.search(r"R\d{5}", text), "resident ID leaked")
        self.assertNotIn("Synthetic Resident", text)
        self.assertIsNone(re.search(r"\b(19|20)\d\d-\d\d-\d\d\b", text), "exact date leaked")


if __name__ == "__main__":
    unittest.main()
