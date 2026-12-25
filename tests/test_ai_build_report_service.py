import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock
from ai_build_policy import vehicle_key
from build_orders import Orders
from garage_store import Garage
from build_subscriptions import Subscriptions
from build_report_service import create_report

class ReportServiceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        p=str(Path(t.name)/"db")
        self.orders=Orders(p)
        self.garage=Garage(p)
        self.subs=Subscriptions(p)
        self.v=vehicle_key("VIC","ABC123")
        self.order=self.orders.create("alice",self.v,"single")
        self.part={"id":"fixture-only","price_cents":10000,"fitment_verified":True}
        self.generator=Mock(return_value={"parts":[self.part]})
        self.args=dict(path=p,account="alice",vehicle=self.v,mode="safe_power",budget_cents=100000,order_id=self.order,subscription_id=None,subscriptions=self.subs,garage=self.garage,resolve_vehicle=Mock(return_value=dict(make="Holden",model="Commodore",year=2015,engine="V8",body="sedan")),verified_catalogue=Mock(return_value=[self.part]),generator=self.generator)
    def test_unpaid(self):
        with self.assertRaises(PermissionError): create_report(**self.args)
        self.generator.assert_not_called()
    def test_paid(self):
        self.orders.mark_paid(self.order,"pi_test",110,"aud")
        result=create_report(**self.args)
        self.assertEqual(self.garage.list("alice")[0]["id"],result["build_id"])
        with self.assertRaises(PermissionError): create_report(**self.args)
        self.assertEqual(self.generator.call_count,1)
    def test_generation_failure(self):
        self.orders.mark_paid(self.order,"pi_test",110,"aud")
        self.generator.side_effect=RuntimeError("Unavailable")
        with self.assertRaises(RuntimeError): create_report(**self.args)
        self.generator.side_effect=None
        create_report(**self.args)
    def test_subscription(self):
        self.subs.bind("sub_test","alice",self.v)
        self.subs.renew("sub_test",4102444800)
        for _ in range(2): create_report(**dict(self.args,subscription_id="sub_test"))
        self.assertEqual(len(self.garage.list("alice")),2)
    def test_wrong_vehicle(self):
        self.subs.bind("sub_test","alice",self.v)
        self.subs.renew("sub_test",4102444800)
        with self.assertRaises(PermissionError): create_report(**dict(self.args,subscription_id="sub_test",vehicle=vehicle_key("NSW","ABC123")))
        self.generator.assert_not_called()

    def test_empty_catalogue_preserves_payment(self):
        self.orders.mark_paid(self.order,"pi_test",110,"aud")
        with self.assertRaises(ValueError):
            create_report(**dict(self.args,verified_catalogue=Mock(return_value=[])))
        self.generator.assert_not_called()
        create_report(**self.args)
    def test_empty_report_preserves_payment(self):
        self.orders.mark_paid(self.order,"pi_test",110,"aud")
        self.generator.return_value={"parts":[]}
        with self.assertRaises(ValueError): create_report(**self.args)
        self.generator.return_value={"parts":[self.part]}
        create_report(**self.args)
    def test_automatic_subscription(self):
        self.subs.bind("sub_test","alice",self.v)
        self.subs.renew("sub_test",4102444800)
        create_report(**dict(self.args,order_id=None))
        self.assertEqual(len(self.garage.list("alice")),1)

    def test_missing_exact_engine_preserves_paid_build(self):
        self.orders.mark_paid(self.order,"pi_test",110,"aud")
        identity=dict(make="Holden",model="Commodore",year=2015,engine=None,body="sedan")
        with self.assertRaises(ValueError):
            create_report(**dict(self.args,resolve_vehicle=Mock(return_value=identity)))
        self.args["verified_catalogue"].assert_not_called()
        self.generator.assert_not_called()
        self.assertEqual(self.garage.list("alice"),[])
        create_report(**self.args)

    def test_automatic_subscription_cannot_generate_for_other_rego(self):
        self.subs.bind("sub_test","alice",self.v)
        self.subs.renew("sub_test",4102444800)
        with self.assertRaises(PermissionError):
            create_report(**dict(self.args,order_id=None,vehicle=vehicle_key("VIC","XYZ123")))
        self.generator.assert_not_called()
        self.args["resolve_vehicle"].assert_not_called()
