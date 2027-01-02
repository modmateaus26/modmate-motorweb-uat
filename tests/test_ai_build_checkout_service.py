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

    def test_staging_checkout_preserves_order_and_session(self):
        origin="https://shopthebuild-build-staging.onrender.com"
        for offer,amount in [("single",110),("monthly",500)]:
            with self.subTest(offer=offer):
                start_checkout(**dict(self.args,offer=offer,site_origin=origin,sandbox=True,eligibility=lambda v: True))
                params=self.stripe.call_args.kwargs
                self.assertEqual(params["line_items"][0]["price_data"]["currency"],"aud")
                self.assertEqual(params["line_items"][0]["price_data"]["unit_amount"],amount)
                self.assertEqual(params["success_url"],origin+"/?checkout=success&order_id=order123&session_id={CHECKOUT_SESSION_ID}")
                self.assertEqual(params["cancel_url"],origin+"/?checkout=cancelled")
                self.orders.create.assert_called_with("alice",self.args["vehicle"],offer)

    def test_staging_rejects_production_return_origin(self):
        with self.assertRaises(ValueError):
            start_checkout(**dict(self.args,sandbox=True))
        self.orders.create.assert_not_called()
        self.stripe.assert_not_called()

    def test_staging_no_catalogue_blocks_order_and_stripe(self):
        origin="https://shopthebuild-build-staging.onrender.com"
        for offer in ("single","monthly"):
            for eligible in (None, Mock(return_value=False)):
                with self.subTest(offer=offer, eligible=eligible):
                    with self.assertRaises(ValueError):
                        start_checkout(**dict(self.args,site_origin=origin,sandbox=True,offer=offer,eligibility=eligible))
                    self.orders.create.assert_not_called()
                    self.stripe.assert_not_called()

    def test_staging_resolver_error_blocks_order_and_stripe(self):
        with self.assertRaises(ValueError):
            start_checkout(**dict(self.args,site_origin="https://shopthebuild-build-staging.onrender.com",sandbox=True,eligibility=Mock(side_effect=ValueError("Unknown vehicle"))))
        self.orders.create.assert_not_called()
        self.stripe.assert_not_called()
