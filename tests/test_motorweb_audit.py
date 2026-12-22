"""Published UAT examples only. No network or client certificate needed."""
import io
import json
import unittest
import urllib.parse
import urllib.request
from unittest.mock import patch

import app
from ai_build_policy import vehicle_key
from test_staging_checkout_eligibility import extract_function


class LookupTests(unittest.TestCase):
    def request(self, query):
        status = []
        app.application(dict(PATH_INFO="/api/motorweb/lookup", REQUEST_METHOD="GET",
                             QUERY_STRING=query), lambda code, headers: status.append(code))
        return status[0]

    @patch.object(app, "lookup", return_value=[])
    def test_provider_allowlist(self, lookup):
        for (state, plate), vin in app.TEST_VEHICLES.items():
            self.assertEqual(self.request(f"plate={plate.lower()}&jurisdiction={state}"), "200 OK")
            lookup.assert_called_with((("plate", plate), ("jurisdiction", state)))
            self.assertEqual(self.request("vin="+vin.lower()), "200 OK")
            lookup.assert_called_with((("vin", vin),))
        lookup.reset_mock()
        for query in ("vin=INVALID", "plate=CB03&jurisdiction=VIC",
                      "plate=CB03&jurisdiction=QLD&vin=", "vin="+vin+"&vin="):
            self.assertEqual(self.request(query), "400 Bad Request")
        lookup.assert_not_called()

    @patch.object(urllib.request, "urlopen")
    def test_ambiguous_plate_and_exact_vin(self, fetch):
        scope = dict(urllib=urllib, json=json)
        exec(extract_function("resolve_motorweb_uat"), scope)
        resolve = scope["resolve_motorweb_uat"]
        vin = app.TEST_VEHICLES["WA", "60KBC"]
        with self.assertRaises(ValueError):
            resolve(vehicle_key("WA", "60KBC", "A"*17))
        fetch.assert_not_called()
        fetch.return_value = io.BytesIO(b'{"vehicles":[{},{}]}')
        with self.assertRaises(ValueError):
            resolve(vehicle_key("WA", "60KBC"))
        self.assertTrue(fetch.call_args.args[0].endswith("?plate=60KBC&jurisdiction=WA"))
        fetch.return_value = io.BytesIO(b'{"vehicles":[{"vehicle-description":"2.0L 4cyl Petrol"}]}')
        result = resolve(vehicle_key("WA", "60KBC", vin))
        self.assertTrue(fetch.call_args.args[0].endswith("?vin="+vin))
        self.assertIsNone(result["engine"])
