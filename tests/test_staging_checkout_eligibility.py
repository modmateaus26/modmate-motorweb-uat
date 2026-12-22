"""Exercise staging checkout functions without importing the service or calling Stripe."""
import ast
import html
import io
import os
import unittest
import urllib.parse
from http.cookies import SimpleCookie
from pathlib import Path
from unittest.mock import Mock, patch

from ai_build_policy import vehicle_key
from build_checkout_service import start_checkout

SOURCE = Path(__file__).resolve().parents[1] / "build_staging.py"
ORIGIN = "https://shopthebuild-build-staging.onrender.com"


def extract_function(name, marker=None):
    # Importing build_staging would initialize its database and make network requests.
    # Compile only the exact function body from the working source instead.
    tree = ast.parse(SOURCE.read_text(encoding="utf-8"))
    matches = [node for node in tree.body if isinstance(node, ast.FunctionDef)
               and node.name == name and (marker is None or marker in ast.unparse(node))]
    assert len(matches) == 1, (name, marker)
    return compile(ast.Module(body=matches, type_ignores=[]), str(SOURCE), "exec")


class StagingCheckoutTests(unittest.TestCase):
    @patch.dict(os.environ, AI_BUILD_ENABLED="true")
    def test_only_victorian_pilot_keys_use_real_catalogue_exception(self):
        from report_catalogue_adapter import report_catalogue

        motorweb = Mock()
        scope = dict(os=os, resolve_motorweb_uat=motorweb)
        for name in ("resolve_pilot_vehicle", "staging_checkout_eligibility"):
            exec(extract_function(name), scope)
        eligible = scope["staging_checkout_eligibility"]
        for plate, variant in (("PILOTGT", "GT"), ("PILOTGTS", "GTS")):
            key = vehicle_key("VIC", plate)
            identity = scope["resolve_pilot_vehicle"](key)
            self.assertEqual(identity["variant"], variant)
            self.assertTrue(eligible(key))
            motorweb.assert_not_called()
            self.assertEqual(report_catalogue(identity), [])
            parts = report_catalogue(identity, staging_factory_airbox_fixture=True)
            self.assertEqual([p["id"] for p in parts], ["kn-33-2300-2015-" + variant.lower()])
            motorweb.return_value = dict(identity, source="MotorWeb")
            for other in (vehicle_key("NSW", plate), vehicle_key("VIC", "OTHER"),
                          vehicle_key("VIC", plate, "A" * 17)):
                self.assertFalse(eligible(other))
                motorweb.assert_called_once_with(other)
                motorweb.reset_mock()

    def test_catalogue_preflight_fails_closed(self):
        resolver = Mock(return_value={"make": "Toyota", "model": "86", "year": 2015,
                                      "engine": "FA20D", "body": "coupe", "variant": "GT"})
        scope = {"os": os, "resolve_pilot_vehicle": resolver}
        exec(extract_function("staging_checkout_eligibility"), scope)
        eligibility = scope["staging_checkout_eligibility"]
        vehicle = vehicle_key("VIC", "PILOTGT")
        with patch.dict(os.environ, {"AI_BUILD_ENABLED": "false"}):
            self.assertFalse(eligibility(vehicle))
        resolver.assert_not_called()
        with patch.dict(os.environ, {"AI_BUILD_ENABLED": "true"}):
            with patch("report_catalogue_adapter.report_catalogue", return_value=[]):
                self.assertFalse(eligibility(vehicle))
            resolver.assert_called_once_with(vehicle)
            with patch("report_catalogue_adapter.report_catalogue", return_value=[{"id": "synthetic"}]):
                self.assertTrue(eligibility(vehicle))

    def test_hosted_checkout_uses_same_prepayment_gate(self):
        import tempfile
        from pilot_payments import OneOff
        with tempfile.TemporaryDirectory() as tmp:
            stripe, gate = Mock(), Mock(return_value=False)
            checkout = OneOff(str(Path(tmp)/'test.db'), stripe, gate)
            for offer in ("single", "unlimited", "monthly"):
                with self.assertRaises(ValueError):
                    checkout.checkout("account", vehicle_key("VIC","PILOTGT"),offer)
            stripe.assert_not_called()
            gate.return_value = True
            stripe.return_value = dict(id="cs_test_1",status="open",livemode=False,url="https://checkout.stripe.com/test")
            checkout.checkout("account", vehicle_key("VIC","PILOTGT"),"single")
            stripe.assert_called_once()
