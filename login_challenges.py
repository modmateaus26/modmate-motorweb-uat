"""One-use Google login challenges, bound to the browser by a secure cookie."""
import secrets
import sqlite3
import time
import hashlib
from contextlib import closing
from google_login import google_account

class LoginChallenges:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS login_challenges (digest TEXT PRIMARY KEY, nonce TEXT NOT NULL, expires INTEGER NOT NULL)")
    def issue(self):
        token=secrets.token_urlsafe(32)
        nonce=secrets.token_urlsafe(32)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("DELETE FROM login_challenges WHERE expires<=?",(int(time.time()),))
            db.execute("INSERT INTO login_challenges VALUES(?,?,?)",(self.digest(token),nonce,int(time.time())+300))
        return token,nonce
    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()
    def consume(self,token):
        if not isinstance(token,str) or not 40<=len(token)<=128:
            raise PermissionError("Invalid login challenge")
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            key=self.digest(token)
            row=db.execute("SELECT nonce FROM login_challenges WHERE digest=? AND expires>?",(key,int(time.time()))).fetchone()
            db.execute("DELETE FROM login_challenges WHERE digest=?",(key,))
        if not row: raise PermissionError("Expired or used login challenge")
        return row[0]
    @staticmethod
    def cookie(token):
        return "__Host-stb_login="+token+"; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=300"

def complete_login(challenges,sessions,challenge_token,id_token,*,verifier=None):
    nonce=challenges.consume(challenge_token)
    account=google_account(id_token,nonce,verifier=verifier)
    return sessions.issue(account)
