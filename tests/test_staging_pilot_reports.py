"""Offline paid-report regression with real catalogue and isolated SQLite."""
import json
import os
import tempfile
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import Mock, patch

from ai_build_engine import generate_build
from ai_build_policy import vehicle_key
from build_checkout_service import start_checkout
from build_orders import Orders
from build_report_service import create_report
from garage_store import Garage
from report_catalogue_adapter import report_catalogue
from test_staging_checkout_eligibility import ORIGIN, extract_function


class PilotReports(unittest.TestCase):
    @patch.dict(os.environ, AI_BUILD_ENABLED="true", STRIPE_BUILD_SINGLE_PRICE_ID="")
    def test_paid_pilots(self):
        scope = {"os": os}
        for name in ("resolve_pilot_vehicle", "staging_checkout_eligibility"):
            exec(extract_function(name), scope)
        for plate, other in (("PILOTGT", "PILOTGTS"), ("PILOTGTS", "PILOTGT")):
            with self.subTest(plate=plate), tempfile.TemporaryDirectory() as tmp:
                path = str(Path(tmp) / "pilot.db")
                orders = Orders(path)
                garage = Garage(path)
                key = vehicle_key("VIC", plate)
                stripe = Mock(return_value={"url": "https://checkout.stripe.com/test"})
                result = start_checkout(account="pilot", vehicle=key, offer="single", orders=orders,
                                        stripe_create=stripe, site_origin=ORIGIN, sandbox=True,
                                        eligibility=scope["staging_checkout_eligibility"])
                order = result["order_id"]
                price = stripe.call_args.kwargs["line_items"][0]["price_data"]
                self.assertEqual((price["currency"], price["unit_amount"]), ("aud", 110))
                expected = "kn-33-2300-2015-" + plate[5:].lower()
                transport = Mock(return_value={"choices": [{"message": {
                    "content": json.dumps({"selected_ids": [expected]})}}]})
                report = partial(create_report, path=path, account="pilot", mode="best_value",
                                 order_id=order, subscription_id=None, subscriptions=None,
                                 budget_cents=10799, garage=garage,
                                 resolve_vehicle=scope["resolve_pilot_vehicle"],
                                 verified_catalogue=partial(report_catalogue, staging_factory_airbox_fixture=True),
                                 generator=partial(generate_build, transport=transport))
                with self.assertRaises(PermissionError):
                    report(vehicle=key)
                self.assertTrue(orders.mark_paid(order, "pi_fixture", 110, "aud"))
                with self.assertRaises(PermissionError):
                    report(vehicle=vehicle_key("VIC", other))
                with self.assertRaises(ValueError):
                    report(vehicle=key, budget_cents=10798)
                transport.assert_not_called()
                saved = report(vehicle=key)
                with self.assertRaises(PermissionError):
                    report(vehicle=key)
                transport.assert_called_once()
                build, = Garage(path).list("pilot")
                self.assertEqual(build["id"], saved["build_id"])
                self.assertEqual(build["report"]["parts"][0]["id"], expected)
                self.assertEqual(build["report"]["parts_total_cents"], 10799)
                self.assertEqual(garage.list("other"), [])
