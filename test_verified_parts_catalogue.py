import unittest
from verified_parts_catalogue import verified_parts

class CatalogueTests(unittest.TestCase):
    def setUp(self):
        self.identity = dict(make="TEST",model="TEST",year="2020",engine="TEST-A",body="UTE",variant="R")
        self.part = dict(id="fixture",name="Synthetic fixture",manufacturer="TEST",part_number="TEST-1",category="test",price_source="https://example.invalid/price",fitment_source="https://example.invalid/fitment",verified_at="2026-12-20",price_cents=100,currency="aud",fitment_verified=True,identity=self.identity.copy())
    def test_exact_match(self):
        self.assertEqual(len(verified_parts(self.identity,[self.part])),1)
    def test_wrong_year_engine_variant(self):
        for field,value in (("year","2021"),("engine","TEST-B"),("variant","S")):
            with self.subTest(field=field):
                self.assertEqual(verified_parts(dict(self.identity,**{field:value}),[self.part]),[])
    def test_missing_engine(self):
        with self.assertRaises(ValueError):
            verified_parts(dict(self.identity,engine=None),[self.part])
    def test_missing_evidence(self):
        self.assertEqual(verified_parts(self.identity,[dict(self.part,fitment_source="")]),[])
    def test_unverified_or_invalid_price(self):
        for change in (dict(fitment_verified=False),dict(price_cents=0),dict(currency="usd")):
            self.assertEqual(verified_parts(self.identity,[dict(self.part,**change)]),[])
    def test_duplicate(self):
        with self.assertRaises(ValueError):
            verified_parts(self.identity,[self.part,self.part])

if __name__ == "__main__":
    unittest.main()
