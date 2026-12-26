"""Session storage for accounts authenticated by a trusted identity provider."""
import hashlib
import secrets
import sqlite3
from build_database import connect
import time
from contextlib import closing

class Sessions:
    def __init__(self,path):
        self.path=path
        with closing(connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS sessions (digest TEXT PRIMARY KEY, account TEXT NOT NULL, expires INTEGER NOT NULL)")
    def issue(self, authenticated_account):
        if not isinstance(authenticated_account,str) or not authenticated_account.strip():
            raise PermissionError("Verified account required")
        token=secrets.token_urlsafe(32)
        with closing(connect(self.path)) as db, db:
            db.execute("DELETE FROM sessions WHERE expires<=?",(int(time.time()),))
            db.execute("INSERT INTO sessions VALUES (?,?,?)",(self.digest(token),authenticated_account,int(time.time())+86400))
        return token
    @staticmethod
    def digest(token):
        return hashlib.sha256(token.encode()).hexdigest()
    def account(self,token):
        if not isinstance(token,str) or not 40<=len(token)<=128:
            return None
        with closing(connect(self.path)) as db:
            row=db.execute("SELECT account FROM sessions WHERE digest=? AND expires>?",(self.digest(token),int(time.time()))).fetchone()
        return row[0] if row else None
    def revoke(self,token):
        if isinstance(token,str):
            with closing(connect(self.path)) as db, db:
                db.execute("DELETE FROM sessions WHERE digest=?",(self.digest(token),))
    @staticmethod
    def cookie(token):
        return "__Host-stb_session="+token+"; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age=86400"
