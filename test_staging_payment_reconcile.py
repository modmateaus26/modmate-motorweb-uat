import os
import tempfile
import time
import unittest
from unittest.mock import patch
from ai_build_policy import vehicle_key
from build_orders import Orders
from build_subscriptions import Subscriptions
from staging_payment_reconcile import reconcile

class PaymentTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = self.tmp.name + "/test.sqlite"
        self.orders = Orders(self.path)
        self.subs = Subscriptions(self.path)
        self.vehicle = vehicle_key("VIC", "TEST123")
        p = patch.dict(os.environ, {"STRIPE_BUILD_SINGLE_PRICE_ID":"price_single","STRIPE_BUILD_MONTHLY_PRICE_ID":"price_monthly"})
        p.start()
        self.addCleanup(p.stop)

    def fixture(self, offer):
        oid = self.orders.create("account-a", self.vehicle, offer)
        monthly = offer == "monthly"
        amount = 500 if monthly else 110
        line = {"quantity":1,"price":{"id":"price_"+offer},"current_period_end":int(time.time())+3600}
        session = {"id":"cs_test_example","livemode":False,"status":"complete","payment_status":"paid","mode":"subscription" if monthly else "payment","currency":"aud","amount_total":amount,"client_reference_id":oid,"metadata":{"order_id":oid},"payment_intent":"pi_example","subscription":"sub_example"}
        responses = {"checkout/sessions/cs_test_example":session,"checkout/sessions/cs_test_example/line_items":{"data":[line]},"subscriptions/sub_example":{"id":"sub_example","livemode":False,"status":"active","metadata":{"order_id":oid},"items":{"data":[line]},"latest_invoice":"in_example"},"invoices/in_example":{"id":"in_example","livemode":False,"status":"paid","currency":"aud","amount_paid":amount}}
        args = dict(path=self.path,account="account-a",order_id=oid,session_id="cs_test_example",orders=self.orders,subscriptions=self.subs,get=responses.__getitem__)
        return oid, session, args

    def test_mismatched_invoice_and_invalid_quantities(self):
        for field in ("invoice", "quantity", "amount"):
            _, session, args = self.fixture("monthly")
            if field == "invoice":
                args["get"]("invoices/in_example")["id"] = "in_other"
            elif field == "quantity":
                args["get"]("checkout/sessions/cs_test_example/line_items")["data"][0]["quantity"] = True
            else:
                session["amount_total"] = 500.0
            with self.assertRaises(PermissionError):
                reconcile(**args)

    def test_single_consumed_once(self):
        oid, _, args = self.fixture("single")
        self.assertTrue(reconcile(**args)["verified"])
        self.assertTrue(self.orders.consume(oid,"account-a",self.vehicle))
        self.assertFalse(self.orders.consume(oid,"account-a",self.vehicle))

    def test_wrong_account_rejected(self):
        _, _, args = self.fixture("single")
        args["account"] = "account-b"
        with self.assertRaises(PermissionError):
            reconcile(**args)

    def test_unpaid_rejected(self):
        _, session, args = self.fixture("single")
        session["payment_status"] = "unpaid"
        with self.assertRaises(PermissionError):
            reconcile(**args)

    def test_monthly_vehicle_binding(self):
        _, _, args = self.fixture("monthly")
        self.assertTrue(reconcile(**args)["verified"])
        now = int(time.time())
        self.assertTrue(self.subs.allows("sub_example","account-a",self.vehicle,now))
        self.assertFalse(self.subs.allows("sub_example","account-b",self.vehicle,now))
        self.assertFalse(self.subs.allows("sub_example","account-a",vehicle_key("VIC","OTHER"),now))
        self.assertFalse(self.subs.allows("sub_example","account-a",self.vehicle,now+7200))

if __name__ == "__main__":
    unittest.main()
