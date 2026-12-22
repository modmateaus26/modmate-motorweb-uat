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
        fetch.return_value = io.BytesIO(b'{"vehicles":[{"engine":"FA20D","engine-code":"FA20D"}]}')
        self.assertIsNone(resolve(vehicle_key("WA", "60KBC", vin))["engine"])


class EngineEvidenceTests(unittest.TestCase):
    def test_full_factory_record_only(self):
        from engine_evidence import corroborated_engine
        vin = 'A' * 17
        row = dict(vin=vin, make='Demo', model='A', year='2015', variant='GT',
                   **{'body-style':'coupe', 'engine-code':'TEST1','drivetrain':'RWD','transmission-code':'TEST6'})
        sheet = dict(row, market='AU', document_id='fixture')
        self.assertEqual(corroborated_engine(vin, row, [sheet]), 'TEST1')
        self.assertIsNone(corroborated_engine(vin, dict(row, drivetrain='AWD'), [sheet]))
        self.assertIsNone(corroborated_engine(vin, row, [dict(sheet, **{'transmission-code':'OTHER'})]))
        for key in sheet:
            self.assertIsNone(corroborated_engine(vin, row, [dict(sheet, **{key:''})]))
        for records in ([], [sheet, sheet], [dict(sheet, market='US')]):
            self.assertIsNone(corroborated_engine(vin, row, records))
        self.assertIsNone(corroborated_engine(vin[:9], row, [sheet]))

    @patch.object(app, 'lookup', side_effect=TimeoutError('sensitive details'))
    def test_timeout_is_generic(self, lookup):
        statuses = []
        body = app.application(dict(PATH_INFO='/api/motorweb/lookup', REQUEST_METHOD='GET',
                                    QUERY_STRING='plate=CB03&jurisdiction=QLD'),
                               lambda code, headers: statuses.append(code))
        self.assertEqual(statuses, ['504 Gateway Timeout'])
        self.assertNotIn(b'sensitive', body[0])

    def test_projection_diagnostic_reports_counts_only(self):
        from engine_evidence import inspect_projection
        counts = inspect_projection(b'<auto-description><vehicle><engine-code>TEST</engine-code>'
                                    b'<vin>PRIVATE</vin><engine-number>serial</engine-number>'
                                    b'</vehicle></auto-description>')
        self.assertEqual(counts['engine-code'], 1)
        self.assertEqual(counts['engine'], 0)
        self.assertEqual(counts['vin'], 1)
        self.assertTrue(all(type(n) is int for n in counts.values()))
