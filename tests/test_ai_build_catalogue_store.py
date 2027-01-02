import json
import tempfile
import unittest
from pathlib import Path
from catalogue_store import Catalogue

class CatalogueStoreTests(unittest.TestCase):
    def test_load_and_filter(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"parts.json"
            identity=dict(make="Audi",model="S3",year=2018,engine="EA888",body="sedan",emissions="non-gpf",variant="S3 Sportback")
            part=dict(identity,id="test-only",years=[2018],reviewed=True,availability="in_stock",fitment_conditions=[],market="AU",source_url="https://example.com/test",price_cents=10000,currency="aud")
            p.write_text(json.dumps([part,dict(part,id="wrong",years=[2019])]))
            self.assertEqual([x["id"] for x in Catalogue(p)(identity)],["test-only"])
    def test_invalid_file(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"parts.json"
            p.write_text("{}")
            with self.assertRaises(ValueError): Catalogue(p)({})
