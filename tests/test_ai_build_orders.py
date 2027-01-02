import unittest
import tempfile
from pathlib import Path
from build_orders import Orders
from ai_build_policy import vehicle_key

class OrderTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.o=Orders(str(Path(t.name)/"orders.db"))
        self.v=vehicle_key("VIC","ABC123")
        self.id=self.o.create("alice",self.v,"single")
    def pay(self):
        return self.o.mark_paid(self.id,"pi_test",110,"aud")
    def test_unpaid(self):
        self.assertFalse(self.o.consume(self.id,"alice",self.v))
    def test_once(self):
        self.assertTrue(self.pay())
        self.assertTrue(self.o.consume(self.id,"alice",self.v))
        self.assertFalse(self.o.consume(self.id,"alice",self.v))
    def test_other_account(self):
        self.pay()
        self.assertFalse(self.o.consume(self.id,"bob",self.v))
    def test_other_vehicle(self):
        self.pay()
        self.assertFalse(self.o.consume(self.id,"alice",vehicle_key("NSW","ABC123")))
    def test_wrong_amount_currency(self):
        self.assertFalse(self.o.mark_paid(self.id,"pi_test",100,"aud"))
        self.assertFalse(self.o.mark_paid(self.id,"pi_test",110,"usd"))
    def test_replay(self):
        self.assertTrue(self.pay())
        self.assertTrue(self.pay())
        other=self.o.create("alice",self.v,"single")
        self.assertFalse(self.o.mark_paid(other,"pi_test",110,"aud"))
    def test_monthly_not_single(self):
        other=self.o.create("alice",self.v,"monthly")
        self.assertFalse(self.o.mark_paid(other,"pi_month",500,"aud"))
