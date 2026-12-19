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
