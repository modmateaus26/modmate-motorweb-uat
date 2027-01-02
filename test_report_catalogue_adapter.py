import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import report_catalogue_adapter as adapter

class CatalogueAdapterTests(unittest.TestCase):
    def test_gate(self):
        identity=dict(make="HSV",model="Maloo",year=2014,engine="LS3",body="ute",variant="R8")
        part=dict(identity=identity,id="test",name="Fixture",manufacturer="Fixture",part_number="test",category="test",price_source="https://example.com",fitment_source="https://example.com",verified_at="2026-12-21",price_cents=100,currency="aud",fitment_verified=True,fitment_conditions=[],availability="in_stock")
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"catalogue.json"
            with patch.object(adapter,"CATALOGUE",path):
                self.assertEqual(adapter.report_catalogue(identity),[])
                for status,record,expected in [
                    ("research_only",part,0),
                    ("approved_for_reports",dict(part,availability="backorder"),0),
                    ("approved_for_reports",dict(part,fitment_conditions=["fixed tips"]),0),
                    ("approved_for_reports",dict(part,fitment_verified=False),0),
                    ("approved_for_reports",dict(part,identity=dict(identity,engine="LSA")),0),
                    ("approved_for_reports",part,1)]:
                    path.write_text(json.dumps(dict(status=status,parts=[record])))
                    self.assertEqual(len(adapter.report_catalogue(identity)),expected)

    def test_repository_catalogue_is_fail_closed_until_approved(self):
        identity=dict(make="HSV",model="Maloo",year=2014,engine="LS3",body="ute",variant="R8")
        data=json.loads(adapter.CATALOGUE.read_text(encoding="utf-8"))
        if data.get("status") != "approved_for_reports":
            self.assertEqual(adapter.report_catalogue(identity),[])
        else:
            self.assertIsInstance(data.get("parts"),list)

    def test_pilot_catalogue_exact_variant_and_engine(self):
        identity=dict(make="Toyota",model="86",year=2015,engine="FA20D",body="coupe",variant="GT")
        data=json.loads(adapter.CATALOGUE.read_text(encoding="utf-8"))
        if data.get("status") != "approved_for_reports":
            self.skipTest("Pilot catalogue not approved")
        for field,value in (("engine","FA24"),("year",2016),("variant","Unknown"),("body","ute")):
            self.assertEqual(adapter.report_catalogue(dict(identity,**{field:value})),[])


    def test_staging_airbox_fixture_is_narrow_and_opt_in(self):
        for variant in ("GT", "GTS"):
            identity=dict(make="Toyota",model="86",year=2015,engine="FA20D",body="coupe",variant=variant,source="staging pilot fixture")
            part=dict(identity=identity,id="test",name="Fixture",manufacturer="Fixture",part_number="test",category="test",price_source="https://example.com",fitment_source="https://example.com",verified_at="2026-12-21",price_cents=100,currency="aud",fitment_verified=True,fitment_conditions=["Compatible factory airbox confirmed"],availability="in_stock")
            with tempfile.TemporaryDirectory() as tmp:
                path=Path(tmp)/"catalogue.json"
                with patch.object(adapter,"CATALOGUE",path):
                    path.write_text(json.dumps(dict(status="approved_for_reports",parts=[part])))
                    self.assertEqual(adapter.report_catalogue(identity),[])
                    self.assertEqual(len(adapter.report_catalogue(identity,staging_factory_airbox_fixture=True)),1)
                    for field,value in (("modified",True),("airbox","aftermarket"),("source","MotorWeb"),("year",2016),("engine","FA24"),("variant","Unknown")):
                        self.assertEqual(adapter.report_catalogue(dict(identity,**{field:value}),staging_factory_airbox_fixture=True),[])
                    for record in (dict(part,availability="backorder"),dict(part,fitment_verified=False),dict(part,fitment_conditions=["Other condition"])):
                        path.write_text(json.dumps(dict(status="approved_for_reports",parts=[record])))
                        self.assertEqual(adapter.report_catalogue(identity,staging_factory_airbox_fixture=True),[])
                    path.write_text(json.dumps(dict(status="research_only",parts=[part])))
                    self.assertEqual(adapter.report_catalogue(identity,staging_factory_airbox_fixture=True),[])

if __name__ == "__main__":
    unittest.main()
