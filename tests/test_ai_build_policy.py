import unittest
from ai_build_policy import *

class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.car = vehicle_key("vic", "ABC-123", "WVWZZZ1JZXW000001")
        self.sub = Subscription("account-a", self.car, 200, "active")
        self.identity = dict(make="Audi", model="S3", year=2018, engine="EA888", body="Sedan")

    def test_prices(self):
        self.assertEqual((CURRENCY, SINGLE_BUILD_CENTS, MONTHLY_BUILD_CENTS), ("aud",110,500))

    def test_same_car(self):
        self.assertTrue(subscription_allows(self.sub,"account-a",vehicle_key("VIC","abc123",self.car.vin),100))

    def test_other_plate(self):
        self.assertFalse(subscription_allows(self.sub,"account-a",vehicle_key("VIC","XYZ123"),100))

    def test_other_state(self):
        self.assertFalse(subscription_allows(self.sub,"account-a",vehicle_key("NSW","ABC123",self.car.vin),100))

    def test_other_account(self):
        self.assertFalse(subscription_allows(self.sub,"account-b",self.car,100))

    def test_vin_mismatch_or_missing(self):
        for vin in ("", "WVWZZZ1JZXW000002"):
            self.assertFalse(subscription_allows(self.sub,"account-a",vehicle_key("VIC","ABC123",vin),100))

    def test_expiry(self):
        self.assertFalse(subscription_allows(self.sub,"account-a",self.car,200))

    def test_cancelled(self):
        self.assertFalse(subscription_allows(Subscription("account-a",self.car,200,"cancelled"),"account-a",self.car,100))

    def test_cancel_at_period_end(self):
        self.assertTrue(subscription_allows(Subscription("account-a",self.car,200,"cancel_at_period_end"),"account-a",self.car,100))

    def test_modes(self):
        for mode in BUILD_MODES:
            self.assertEqual(build_request(mode,self.car,self.identity,10000)["mode"],mode)

    def test_incomplete_identity(self):
        with self.assertRaises(ValueError):
            build_request("safe_power",self.car,dict(self.identity,engine=""),10000)

    def test_invalid_budget(self):
        with self.assertRaises(ValueError):
            build_request("safe_power",self.car,self.identity,0)

if __name__ == "__main__":
    unittest.main()
