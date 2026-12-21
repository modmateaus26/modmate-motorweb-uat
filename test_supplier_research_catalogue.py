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

    def test_structured_vehicle_and_manufacturer_evidence(self):
        for row in self.rows:
            with self.subTest(part=row["id"]):
                config = row["vehicle_configuration"]
                self.assertTrue(all(config["target"][k] == v for k, v in row["identity"].items()))
                self.assertEqual(config["target"]["series"], "VF GEN-F")
                self.assertEqual(config["target"]["engine_displacement_l"], 6.2)
                self.assertIs(config["actual_vehicle_configuration_confirmed"], False)
                self.assertEqual(config["standard_325kw_status"], "under_review_not_confirmed")
                self.assertEqual(config["sv_enhanced_340kw_status"], "under_review_not_confirmed")
                self.assertTrue(config["required_hardware"])
                fit = row["manufacturer_fitment_evidence"]
                self.assertEqual(fit["source"], row["fitment_source"])
                self.assertTrue(fit["status"])
                self.assertTrue(fit["summary"])
                self.assertTrue(fit["method"])
                self.assertTrue(fit["checked_on"])
                self.assertEqual(row["manufacturer_fitment_confirmed"],
                                 fit["status"] == "exact_catalogue_variant_conditional")

    def test_offer_evidence_consistent_and_not_live_confirmed(self):
        for row in self.rows:
            with self.subTest(part=row["id"]):
                offer = row["australian_offer_evidence"]
                self.assertEqual(offer["source"], row["price_source"])
                self.assertTrue(offer["stock_source"].startswith("https://"))
                self.assertEqual(offer["advertised_price_cents"], row["price_cents"])
                self.assertEqual(offer["currency"], "AUD")
                self.assertEqual(offer["stock_status"], row["availability"])
                for field in ("seller", "retrieved_on", "snapshot_freshness", "summary", "price_basis"):
                    self.assertTrue(offer[field])
                self.assertIs(offer["stock_verified_live"], False)
                self.assertIs(offer["delivery_and_fees_confirmed"], False)
                self.assertNotEqual(row["availability"], "in_stock")

    def test_written_rights_and_no_contact(self):
        for row in self.rows:
            with self.subTest(part=row["id"]):
                rights = row["written_permission_evidence"]
                for field in ("data", "image", "retailer_data_permission"):
                    self.assertEqual(rights[field], "no_written_permission_on_record")
                self.assertIsNone(rights["data_permission_document"])
                self.assertIsNone(rights["image_permission_document"])
                self.assertIs(rights["supplier_contacted"], False)
                self.assertTrue(rights["public_terms_source"].startswith("https://"))
                self.assertTrue(rights["public_terms_summary"])
                self.assertTrue(rights["checked_on"])
                self.assertIsNone(row["image_url"])

    def test_conflicting_and_discontinued_offers_not_promoted(self):
        rows = {row["part_number"]: row for row in self.rows}
        self.assertEqual(rows["DBA42065S"]["price_cents"], 71995)
        self.assertEqual(rows["DBA42065S"]["availability"], "conflicting_stock_call_to_confirm")
        self.assertEqual(rows["PP5381-59"]["availability"], "conflicting_stock_call_to_confirm")
        self.assertEqual(rows["BR9609"]["availability"], "discontinued")
        self.assertEqual(rows["BR9610"]["availability"], "out_of_stock")
        self.assertEqual(rows["DBA42066OESR"]["availability"], "special_order")
        self.assertEqual(rows["DBA42065"]["availability"], "special_order")

if __name__ == "__main__":
    unittest.main()
