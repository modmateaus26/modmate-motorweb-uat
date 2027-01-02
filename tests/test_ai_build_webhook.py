import unittest
import hashlib
import hmac
import json
from unittest.mock import Mock
from stripe_build_webhook import handle_single

class WebhookTests(unittest.TestCase):
    def setUp(self):
        self.orders=Mock()
        self.orders.mark_paid.return_value=True
        self.event={"livemode":False,"type":"payment_intent.succeeded","data":{"object":{"id":"pi_test","status":"succeeded","livemode":False,"amount_received":110,"currency":"aud","metadata":{"order_id":"order1"}}}}
    def call(self, secret="test", now=1000):
        raw=json.dumps(self.event).encode()
        sig=hmac.new(secret.encode(),b"1000."+raw,hashlib.sha256).hexdigest()
        return handle_single(raw,"t=1000,v1="+sig,"test",self.orders,now=now)
    def test_valid(self):
        self.assertTrue(self.call())
        self.orders.mark_paid.assert_called_once_with("order1","pi_test",110,"aud")
    def test_forged(self):
        with self.assertRaises(ValueError): self.call(secret="wrong")
        self.orders.mark_paid.assert_not_called()
    def test_expired(self):
        with self.assertRaises(ValueError): self.call(now=1301)
        self.orders.mark_paid.assert_not_called()
    def test_live_rejected(self):
        self.event["livemode"]=True
        with self.assertRaises(ValueError): self.call()
    def test_unrelated(self):
        self.event["type"]="payment_intent.created"
        self.assertFalse(self.call())
        self.orders.mark_paid.assert_not_called()
    def test_unsuccessful(self):
        self.event["data"]["object"]["status"]="processing"
        self.assertFalse(self.call())
        self.orders.mark_paid.assert_not_called()
