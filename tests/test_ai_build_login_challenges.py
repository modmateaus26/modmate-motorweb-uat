import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from login_challenges import LoginChallenges, complete_login
from account_sessions import Sessions

class LoginChallengeTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        path=str(Path(t.name)/"auth.db")
        self.challenges=LoginChallenges(path)
        self.sessions=Sessions(path)
    def test_one_use(self):
        token,nonce=self.challenges.issue()
        self.assertEqual(self.challenges.consume(token),nonce)
        with self.assertRaises(PermissionError): self.challenges.consume(token)
    def test_expiry(self):
        with patch("login_challenges.time.time",return_value=1000):
            token,_=self.challenges.issue()
        with patch("login_challenges.time.time",return_value=1300):
            with self.assertRaises(PermissionError): self.challenges.consume(token)
    def test_verified_login(self):
        token,nonce=self.challenges.issue()
        claims=dict(iss="accounts.google.com",aud="test-client",nonce=nonce,email_verified=True,sub="alice")
        with patch.dict("os.environ",{"GOOGLE_CLIENT_ID":"test-client"}):
            session=complete_login(self.challenges,self.sessions,token,"id-token",verifier=lambda *_:claims)
        self.assertEqual(self.sessions.account(session),"google:alice")
    def test_wrong_nonce(self):
        token,_=self.challenges.issue()
        claims=dict(iss="accounts.google.com",aud="test-client",nonce="wrong",email_verified=True,sub="alice")
        with patch.dict("os.environ",{"GOOGLE_CLIENT_ID":"test-client"}):
            with self.assertRaises(PermissionError):
                complete_login(self.challenges,self.sessions,token,"id-token",verifier=lambda *_:claims)
    def test_cookie(self):
        token,_=self.challenges.issue()
        cookie=self.challenges.cookie(token)
        for flag in ("Secure","HttpOnly","SameSite=Strict","Max-Age=300"):
            self.assertIn(flag,cookie)
