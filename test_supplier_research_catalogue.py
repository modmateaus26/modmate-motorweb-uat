"""Regression checks for the research-only catalogue, not an approval system."""
import json
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch

import report_catalogue_adapter as adapter
from verified_parts_catalogue import verified_parts

ROOT = Path(__file__).resolve().parent

class SupplierResearchTests(unittest.TestCase):
    def setUp(self):
        self.path = ROOT / "supplier_research_candidates.json"
        self.data = json.loads(self.path.read_text(encoding="utf-8"))
        self.rows = self.data["candidates"]

    def test_research_records_complete_and_unique(self):
        self.assertEqual(self.data["status"], "research_only_not_for_recommendations")
        self.assertTrue(self.rows)
        self.assertEqual(len({row["id"] for row in self.rows}), len(self.rows))
        for row in self.rows:
            with self.subTest(part=row["id"]):
                for field in ("id", "manufacturer", "part_number", "name", "category",
                              "fitment_source", "price_source", "purchase_url",
                              "availability", "verified_at", "installation", "tuning"):
                    self.assertTrue(row[field], field)
                for field in ("fitment_source", "price_source", "purchase_url"):
                    self.assertTrue(row[field].startswith("https://"), field)
                for field in ("make", "model", "year", "variant", "engine", "body"):
                    self.assertTrue(row["identity"][field], field)
                self.assertEqual(row["currency"], "aud")
                self.assertIs(type(row["price_cents"]), int)
                self.assertGreater(row["price_cents"], 0)
                self.assertTrue(row["fitment_conditions"])
                self.assertTrue(row["approval_blockers"])
                self.assertIs(row["fitment_verified"], False)
                self.assertIs(row["release_approved"], False)
                self.assertIsNone(row["image_url"])
                self.assertNotEqual(row["image_usage_permission"], "granted")

    def test_research_file_cannot_be_served_by_adapter(self):
        for row in self.rows:
            with patch.object(adapter, "CATALOGUE", self.path):
                self.assertEqual(adapter.report_catalogue(row["identity"]), [])

    def test_accidental_envelope_and_boolean_promotion_still_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "catalogue.json"
            with patch.object(adapter, "CATALOGUE", path):
                for row in self.rows:
                    with self.subTest(part=row["id"]):
                        self.assertEqual(verified_parts(row["identity"], [row]), [])
                        for candidate in (row, dict(row, fitment_verified=True, availability="in_stock")):
                            path.write_text(json.dumps({"status": "approved_for_reports", "parts": [candidate]}),
                                            encoding="utf-8")
                            self.assertEqual(adapter.report_catalogue(row["identity"]), [])

    def test_output_claims_not_incremental_gains(self):
        for row in self.rows:
            self.assertIsNone(row["estimated_kw"])
            self.assertIsNone(row["power_gain_kw"])
            if "manufacturer_estimated_total_output_kw" in row:
                self.assertGreater(row["manufacturer_estimated_total_output_kw"], 0)
                self.assertTrue(row["power_evidence"].startswith("https://"))
                self.assertIn("flywheel", row["manufacturer_output_basis"])

    def test_factory_specification_is_not_actual_configuration(self):
        self.assertIs(self.data["vehicle"]["actual_configuration_verified"], False)

if __name__ == "__main__":
    unittest.main()
