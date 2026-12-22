import unittest
from verified_catalogue import verified_parts

class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.identity=dict(make="Audi",model="S3",year=2018,engine="EA888",body="sedan",emissions="non-gpf",variant="S3 Sportback")
        self.part=dict(self.identity,id="fixture",years=[2018],reviewed=True,availability="in_stock",fitment_conditions=[],market="AU",source_url="https://example.com/fixture",price_cents=10000,currency="aud")
    def test_exact(self):
        self.assertTrue(verified_parts(self.identity,[self.part])[0]["fitment_verified"])
    def test_mismatch(self):
        for field,value in dict(make="VW",model="A3",engine="other",body="hatch",emissions="gpf",year=2019,variant="other").items():
            with self.subTest(field=field):
                self.assertEqual(verified_parts(dict(self.identity,**{field:value}),[self.part]),[])
    def test_missing_identity(self):
        for field in self.identity:
            self.assertEqual(verified_parts({k:v for k,v in self.identity.items() if k!=field},[self.part]),[])
    def test_unreviewed_or_unpriced(self):
        for field,value in dict(reviewed=False,market="US",source_url="",price_cents=0,currency="usd",id="").items():
            self.assertEqual(verified_parts(self.identity,[dict(self.part,**{field:value})]),[])

    def test_unknown_stock_conditions_and_inexact_year(self):
        for field in ("availability", "fitment_conditions", "variant"):
            part = {k:v for k,v in self.part.items() if k != field}
            self.assertEqual(verified_parts(self.identity, [part]), [])
        for change in (dict(availability="backorder"), dict(fitment_conditions=["factory only"]),
                       dict(years=[2018.0]), dict(years=None)):
            self.assertEqual(verified_parts(self.identity, [dict(self.part, **change)]), [])
        self.assertEqual(verified_parts(dict(self.identity, year=2018.7), [self.part]), [])
