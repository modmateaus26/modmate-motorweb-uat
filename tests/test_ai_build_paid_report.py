import tempfile
import unittest
from pathlib import Path
from ai_build_policy import vehicle_key
from build_orders import Orders
from garage_store import Garage
from paid_report_store import save_paid_report

class PaidReportTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.path=str(Path(t.name)/"db.sqlite")
        self.orders=Orders(self.path)
        self.garage=Garage(self.path)
        self.v=vehicle_key("VIC","ABC123")
        self.order=self.orders.create("alice",self.v,"single")
    def pay(self):
        self.assertTrue(self.orders.mark_paid(self.order,"pi_test",110,"aud"))
    def save(self,account="alice",vehicle=None,report=None):
        return save_paid_report(self.path,self.order,account,vehicle or self.v,report if report is not None else {"parts":[]})
    def test_unpaid(self):
        with self.assertRaises(PermissionError): self.save()
        self.assertEqual(self.garage.list("alice"),[])
    def test_paid_and_replay(self):
        self.pay()
        bid=self.save()
        self.assertEqual(self.garage.list("alice")[0]["id"],bid)
        with self.assertRaises(PermissionError): self.save()
        self.assertEqual(len(self.garage.list("alice")),1)
    def test_wrong_account(self):
        self.pay()
        with self.assertRaises(PermissionError): self.save(account="bob")
        self.save()
    def test_wrong_vehicle(self):
        self.pay()
        with self.assertRaises(PermissionError): self.save(vehicle=vehicle_key("NSW","ABC123"))
        self.save()
    def test_invalid_report_retry(self):
        self.pay()
        with self.assertRaises(TypeError): self.save(report=object())
        self.save()
