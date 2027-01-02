import unittest
import tempfile
from pathlib import Path
from build_subscriptions import Subscriptions
from ai_build_policy import vehicle_key

class SubscriptionStoreTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=str(Path(t.name)/"billing.db")
        self.s=Subscriptions(self.path)
        self.v=vehicle_key("VIC","ABC123")
        self.s.bind("sub1","alice",self.v)
    def test_pending(self):
        self.assertFalse(self.s.allows("sub1","alice",self.v,1))
    def test_renewal(self):
        self.assertTrue(self.s.renew("sub1",100))
        self.assertTrue(Subscriptions(self.path).allows("sub1","alice",self.v,99))
        self.assertFalse(self.s.allows("sub1","alice",self.v,100))
        self.assertTrue(self.s.renew("sub1",200))
        self.assertTrue(self.s.allows("sub1","alice",self.v,100))
    def test_no_switch(self):
        with self.assertRaises(PermissionError):
            self.s.bind("sub1","alice",vehicle_key("NSW","ABC123"))
        with self.assertRaises(PermissionError):
            self.s.bind("sub1","bob",self.v)
    def test_wrong_account_vehicle(self):
        self.s.renew("sub1",100)
        self.assertFalse(self.s.allows("sub1","bob",self.v,1))
        self.assertFalse(self.s.allows("sub1","alice",vehicle_key("VIC","XYZ"),1))
    def test_replay(self):
        self.s.renew("sub1",100)
        self.assertFalse(self.s.renew("sub1",100))
        self.assertFalse(self.s.renew("sub1",90))
    def test_cancel_at_end(self):
        self.s.renew("sub1",100)
        self.s.cancel("sub1")
        self.assertTrue(self.s.allows("sub1","alice",self.v,99))
        self.assertFalse(self.s.allows("sub1","alice",self.v,100))
    def test_cancel_immediate(self):
        self.s.renew("sub1",100)
        self.s.cancel("sub1",True)
        self.assertFalse(self.s.renew("sub1",200))
        self.assertFalse(self.s.allows("sub1","alice",self.v,1))

    def test_active_lookup_is_vehicle_and_account_scoped(self):
        self.s.renew("sub1",100)
        self.assertEqual(self.s.find_active("alice",self.v,99),"sub1")
        for account,vehicle in [
            ("bob",self.v),
            ("alice",vehicle_key("NSW","ABC123")),
            ("alice",vehicle_key("VIC","XYZ123")),
        ]:
            with self.subTest(account=account,vehicle=vehicle):
                self.assertIsNone(self.s.find_active(account,vehicle,99))
        self.assertIsNone(self.s.find_active("alice",self.v,100))

    def test_active_lookup_requires_bound_vin(self):
        bound=vehicle_key("VIC","VIN123","6G1EK42F06L123456")
        self.s.bind("sub_vin","alice",bound)
        self.s.renew("sub_vin",100)
        self.assertEqual(self.s.find_active("alice",bound,99),"sub_vin")
        self.assertIsNone(self.s.find_active("alice",vehicle_key("VIC","VIN123"),99))
        self.assertIsNone(self.s.find_active("alice",vehicle_key("VIC","VIN123","6G1EK42F06L123457"),99))
