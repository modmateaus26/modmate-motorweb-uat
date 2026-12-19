import unittest
from unittest.mock import Mock
from stripe_monthly_billing import apply_monthly_invoice

class MonthlyInvoiceTests(unittest.TestCase):
    def setUp(self):
        self.store=Mock()
        self.store.renew.return_value=True
        self.invoice=dict(livemode=False,status="paid",currency="aud",amount_paid=500,interval="month",quantity=1,billing_reason="subscription_cycle",subscription_id="sub_test",period_end=2000)
    def test_paid(self):
        self.assertTrue(apply_monthly_invoice(self.store,self.invoice))
        self.store.renew.assert_called_once_with("sub_test",2000)
    def test_initial(self):
        self.invoice["billing_reason"]="subscription_create"
        self.assertTrue(apply_monthly_invoice(self.store,self.invoice))
    def test_invalid_fields(self):
        for key,value in [("livemode",True),("status","open"),("currency","usd"),("amount_paid",499),("interval","year"),("quantity",2),("billing_reason","manual"),("subscription_id","bad"),("period_end",0)]:
            with self.subTest(key=key):
                self.assertFalse(apply_monthly_invoice(self.store,dict(self.invoice,**{key:value})))
        self.store.renew.assert_not_called()
    def test_unknown_or_duplicate(self):
        self.store.renew.return_value=False
        self.assertFalse(apply_monthly_invoice(self.store,self.invoice))
