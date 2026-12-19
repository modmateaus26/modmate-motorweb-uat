import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from account_sessions import Sessions

class SessionTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.s=Sessions(str(Path(t.name)/"accounts.db"))
    def test_issue(self):
        token=self.s.issue("provider:123")
        self.assertEqual(self.s.account(token),"provider:123")
    def test_unknown(self):
        self.assertIsNone(self.s.account("x"*43))
    def test_logout(self):
        token=self.s.issue("a")
        self.s.revoke(token)
        self.assertIsNone(self.s.account(token))
    def test_expiry(self):
        with patch("account_sessions.time.time",return_value=100):
            token=self.s.issue("a")
        with patch("account_sessions.time.time",return_value=86500):
            self.assertIsNone(self.s.account(token))
    def test_requires_account(self):
        with self.assertRaises(PermissionError): self.s.issue("")
    def test_cookie(self):
        cookie=self.s.cookie(self.s.issue("a"))
        for flag in ("__Host-","Secure","HttpOnly","SameSite=Lax","Path=/"):
            self.assertIn(flag,cookie)
    def test_distinct_sessions(self):
        self.assertNotEqual(self.s.issue("a"),self.s.issue("a"))
