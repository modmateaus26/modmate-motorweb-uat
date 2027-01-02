import unittest
from unittest.mock import patch
from google_login import google_account

class GoogleLoginTests(unittest.TestCase):
    def setUp(self):
        p=patch.dict("os.environ",{"GOOGLE_CLIENT_ID":"test-client"})
        p.start()
        self.addCleanup(p.stop)
        self.claims={"iss":"https://accounts.google.com","aud":"test-client","nonce":"nonce","email_verified":True,"sub":"123"}
    def verify(self, **changes):
        return google_account("token","nonce",verifier=lambda t,a:dict(self.claims,**changes))
    def test_valid(self):
        self.assertEqual(self.verify(),"google:123")
    def test_wrong_audience(self):
        with self.assertRaises(PermissionError): self.verify(aud="other")
    def test_wrong_nonce(self):
        with self.assertRaises(PermissionError): self.verify(nonce="other")
    def test_wrong_issuer(self):
        with self.assertRaises(PermissionError): self.verify(iss="other")
    def test_unverified_email(self):
        with self.assertRaises(PermissionError): self.verify(email_verified=False)
    def test_missing_subject(self):
        with self.assertRaises(PermissionError): self.verify(sub="")
    def test_disabled(self):
        with patch.dict("os.environ",{"GOOGLE_CLIENT_ID":""}):
            with self.assertRaises(PermissionError): self.verify()
