import unittest
from unittest.mock import Mock
from ai_build_policy import vehicle_key
from build_checkout_service import start_checkout

class CheckoutServiceTests(unittest.TestCase):
    def setUp(self):
        self.orders=Mock()
        self.orders.create.return_value="order123"
        self.stripe=Mock(return_value={"url":"https://checkout.stripe.com/test"})
        self.args=dict(account="alice",vehicle=vehicle_key("VIC","ABC123"),offer="single",orders=self.orders,stripe_create=self.stripe,site_origin="https://www.shopthebuild.com.au")
    def test_single(self):
        result=start_checkout(**self.args)
        self.assertEqual(result["order_id"],"order123")
        self.assertEqual(self.stripe.call_args.kwargs["mode"],"payment")
        self.assertEqual(self.stripe.call_args.kwargs["line_items"][0]["price_data"]["unit_amount"],110)
    def test_monthly(self):
        start_checkout(**dict(self.args,offer="monthly"))
        self.assertEqual(self.stripe.call_args.kwargs["mode"],"subscription")
        self.assertEqual(self.stripe.call_args.kwargs["line_items"][0]["price_data"]["unit_amount"],500)
    def test_no_account(self):
        with self.assertRaises(PermissionError): start_checkout(**dict(self.args,account=""))
        self.orders.create.assert_not_called()
        self.stripe.assert_not_called()
    def test_redirect(self):
        with self.assertRaises(ValueError): start_checkout(**dict(self.args,site_origin="https://example.com"))
        self.stripe.assert_not_called()
