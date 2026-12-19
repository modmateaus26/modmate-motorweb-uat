import unittest
from ai_build_advisor import advisor_input, validate_selection

class AdvisorTests(unittest.TestCase):
    def setUp(self):
        self.request = {"mode":"safe_power","identity":{"make":"Audi","model":"S3"},"budget_cents":10000}
        self.parts = [
            {"id":"a","name":"A","price_cents":6000,"fitment_verified":True},
            {"id":"b","name":"B","price_cents":5000,"fitment_verified":True},
            {"id":"c","price_cents":100,"fitment_verified":False},
            {"id":"d","price_cents":11000,"fitment_verified":True},
            {"id":"e","price_cents":-1,"fitment_verified":True}]
        self.payload = advisor_input(self.request,self.parts)
    def test_filter(self):
        self.assertEqual([p["id"] for p in self.payload["parts"]],["a","b"])
    def test_valid(self):
        self.assertEqual(validate_selection(self.payload,["a"])["parts_total_cents"],6000)
    def test_unknown(self):
        with self.assertRaises(ValueError): validate_selection(self.payload,["c"])
    def test_duplicate(self):
        with self.assertRaises(ValueError): validate_selection(self.payload,["a","a"])
    def test_budget(self):
        with self.assertRaises(ValueError): validate_selection(self.payload,["a","b"])
    def test_invalid_type(self):
        with self.assertRaises(ValueError): validate_selection(self.payload,"a")
    def test_empty(self):
        self.assertEqual(validate_selection(self.payload,[])["parts_total_cents"],0)
