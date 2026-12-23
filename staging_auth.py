import os, secrets, time, hashlib, re
from urllib.parse import parse_qs
from http.cookies import SimpleCookie
from contextlib import closing
from authlib.integrations.requests_client import OAuth2Session
from authlib.jose import JsonWebToken
from authlib.oidc.core import CodeIDToken
import requests
from build_database import connect

def wrap_auth(app,sessions,path,origin):
    domain=os.environ["AUTH0_DOMAIN"].strip()
    if not re.fullmatch(r"[a-zA-Z0-9.-]+\.auth0\.com",domain): raise ValueError("Invalid Auth0 domain")
    issuer="https://"+domain+"/"
    client=os.environ["AUTH0_CLIENT_ID"]
    secret=os.environ["AUTH0_CLIENT_SECRET"]
    with closing(connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS oidc_pending (digest TEXT PRIMARY KEY, nonce TEXT NOT NULL, verifier TEXT NOT NULL, expires BIGINT NOT NULL)")
    def reply(start,status,body,headers=()):
        start(status,[("Cache-Control","no-store"),("Content-Type","text/plain; charset=utf-8"),*headers])
        return [body.encode()]
    def cookie(name,value,age):
        return name+"="+value+"; Path=/; Secure; HttpOnly; SameSite=Lax; Max-Age="+str(age)
    def digest(s): return hashlib.sha256(s.encode()).hexdigest()
    def oauth():
        return OAuth2Session(client,secret,scope="openid email profile",redirect_uri=origin+"/callback",code_challenge_method="S256",token_endpoint_auth_method="client_secret_post")
    def application(env,start):
        route=env.get("PATH_INFO")
        if route not in ("/login","/callback","/logout"): return app(env,start)
        try:
            cookies=SimpleCookie(env.get("HTTP_COOKIE",""))
            if route=="/logout":
                if env.get("REQUEST_METHOD")!="POST" or env.get("HTTP_ORIGIN")!=origin: return reply(start,"403 Forbidden","Invalid logout")
                if "__Host-stb_session" in cookies: sessions.revoke(cookies["__Host-stb_session"].value)
                return reply(start,"303 See Other","Signed out",[("Location","/"),("Set-Cookie",cookie("__Host-stb_session","",0))])
            if env.get("REQUEST_METHOD")!="GET": return reply(start,"405 Method Not Allowed","GET required")
            if route=="/login":
                state,nonce,verifier=[secrets.token_urlsafe(48) for _ in range(3)]
                with closing(connect(path)) as db, db:
                    db.execute("DELETE FROM oidc_pending WHERE expires<=?",(int(time.time()),))
                    db.execute("INSERT INTO oidc_pending VALUES (?,?,?,?)",(digest(state),nonce,verifier,int(time.time())+600))
                url,_=oauth().create_authorization_url(issuer+"authorize",state=state,nonce=nonce,code_verifier=verifier,prompt="login")
                return reply(start,"302 Found","Redirecting",[("Location",url),("Set-Cookie",cookie("__Host-stb_oidc",state,600))])
            q=parse_qs(env.get("QUERY_STRING",""))
            state=q["state"][0]
            if not secrets.compare_digest(state,cookies["__Host-stb_oidc"].value): raise ValueError()
            with closing(connect(path)) as db, db:
                row=db.execute("DELETE FROM oidc_pending WHERE digest=? AND expires>? RETURNING nonce,verifier",(digest(state),int(time.time()))).fetchone()
            if not row: raise ValueError()
            token=oauth().fetch_token(issuer+"oauth/token",code=q["code"][0],code_verifier=row[1],timeout=15)
            keys=requests.get(issuer+".well-known/jwks.json",timeout=10)
            keys.raise_for_status()
            claims=JsonWebToken(["RS256"]).decode(token["id_token"],keys.json(),claims_cls=CodeIDToken,claims_options={"iss":{"essential":True,"value":issuer},"aud":{"essential":True,"value":client},"sub":{"essential":True},"exp":{"essential":True},"iat":{"essential":True}},claims_params={"nonce":row[0],"client_id":client})
            claims.validate(leeway=30)
            if claims.get("email_verified") is not True: raise ValueError()
            if "__Host-stb_session" in cookies: sessions.revoke(cookies["__Host-stb_session"].value)
            session=sessions.issue(issuer+claims["sub"])
            return reply(start,"303 See Other","Signed in",[("Location","/account-test"),("Set-Cookie",sessions.cookie(session)),("Set-Cookie",cookie("__Host-stb_oidc","",0))])
        except Exception:
            return reply(start,"400 Bad Request","Sign-in could not be completed. Verify your email and try again.")
    return application
