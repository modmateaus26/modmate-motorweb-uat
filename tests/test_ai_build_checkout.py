import unittest
from stripe_build_checkout import checkout_params
from ai_build_policy import vehicle_key

class CheckoutTests(unittest.TestCase):
    def setUp(self):
        self.v=vehicle_key("VIC","ABC123")
    def test_single(self):
        p=checkout_params("a",self.v,"single","order1")
        self.assertEqual(p["mode"],"payment")
        self.assertEqual(p["line_items"][0]["price_data"]["unit_amount"],110)
        self.assertEqual(p["line_items"][0]["price_data"]["currency"],"aud")
    def test_monthly(self):
        p=checkout_params("a",self.v,"monthly","order1")
        self.assertEqual(p["mode"],"subscription")
        self.assertEqual(p["line_items"][0]["price_data"]["unit_amount"],500)
        self.assertEqual(p["line_items"][0]["price_data"]["recurring"],{"interval":"month"})
    def test_order_binding(self):
        p=checkout_params("a",self.v,"monthly","order1")
        self.assertEqual(p["subscription_data"]["metadata"],{"order_id":"order1"})
        self.assertEqual(p["client_reference_id"],"order1")
    def test_missing_account(self):
        with self.assertRaises(ValueError): checkout_params("",self.v,"single","order1")
    def test_missing_order(self):
        with self.assertRaises(ValueError): checkout_params("a",self.v,"single","")
    def test_unknown_offer(self):
        with self.assertRaises(ValueError): checkout_params("a",self.v,"free","order1")
