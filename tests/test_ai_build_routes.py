import io
import json
import unittest
from unittest.mock import Mock
from build_routes import build_routes

class BuildRoutesTests(unittest.TestCase):
    def setUp(self):
        self.sessions=Mock()
        self.sessions.account.return_value="alice"
        self.garage=Mock()
        self.garage.list.return_value=[]
        self.orders=Mock()
        self.orders.create.return_value="order1"
        self.stripe=Mock(return_value={"url":"https://checkout.stripe.com/test"})
        self.app=build_routes(Mock(),sessions=self.sessions,garage=self.garage,orders=self.orders,stripe_create=self.stripe,origin="https://www.shopthebuild.com.au")
    def call(self,path,method="GET",body=None,cookie=True,origin="https://www.shopthebuild.com.au"):
        raw=json.dumps(body).encode() if body else b""
        env={"PATH_INFO":"/api/build/"+path,"REQUEST_METHOD":method,"HTTP_COOKIE":"__Host-stb_session=test" if cookie else "","HTTP_ORIGIN":origin,"CONTENT_LENGTH":str(len(raw)),"wsgi.input":io.BytesIO(raw)}
        start=Mock()
        result=json.loads(b"".join(self.app(env,start)))
        return start.call_args.args[0],result
    def test_session(self):
        self.assertEqual(self.call("session")[1],{"account":True})
        self.assertEqual(self.call("session",cookie=False)[1],{"account":False})
    def test_garage(self):
        self.assertEqual(self.call("garage")[0],"200 OK")
        self.garage.list.assert_called_once_with("alice")
    def test_unavailable_storage_returns_generic_message(self):
        for method in (self.garage.list, self.sessions.account):
            method.side_effect = RuntimeError("private storage details")
            status, response = self.call("garage")
            self.assertEqual(status, "503 Service Unavailable")
            self.assertNotIn("private", response["error"])
            method.side_effect = None

    def test_unauthenticated(self):
        self.assertEqual(self.call("garage",cookie=False)[0],"401 Unauthorized")
        self.garage.list.assert_not_called()
    def test_checkout(self):
        body={"vehicle":{"state":"VIC","plate":"ABC123"},"offer":"single"}
        self.assertEqual(self.call("checkout","POST",body)[0],"200 OK")
        self.assertEqual(self.orders.create.call_args.args[0],"alice")
    def test_cross_origin(self):
        self.assertEqual(self.call("checkout","POST",{},origin="https://example.com")[0],"403 Forbidden")
        self.stripe.assert_not_called()

    def test_staging_checks_eligibility_before_payment(self):
        origin="https://shopthebuild-build-staging.onrender.com"
        gate=Mock(return_value=False)
        self.app=build_routes(Mock(),sessions=self.sessions,garage=self.garage,orders=self.orders,stripe_create=self.stripe,origin=origin,sandbox=True,checkout_eligibility=gate)
        body={"vehicle":{"state":"VIC","plate":"ABC123"},"offer":"single"}
        self.assertEqual(self.call("checkout","POST",body,origin=origin)[0],"400 Bad Request")
        self.orders.create.assert_not_called()
        self.stripe.assert_not_called()
        gate.return_value=True
        self.assertEqual(self.call("checkout","POST",body,origin=origin)[0],"200 OK")
        self.stripe.assert_called_once()
