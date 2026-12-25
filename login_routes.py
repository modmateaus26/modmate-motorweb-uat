"""Same-origin Google login HTTP endpoints for the development application."""
import json
import os
from http.cookies import SimpleCookie
from login_challenges import complete_login

def login_routes(fallback, *, challenges, sessions, origin, verifier=None):
    def app(env,start):
        path=env.get("PATH_INFO")
        if path not in ("/api/build/login/challenge","/api/build/login/google"):
            return fallback(env,start)
        def reply(status,data,cookies=()):
            start(status,[("Content-Type","application/json"),("Cache-Control","no-store")]+[("Set-Cookie",c) for c in cookies])
            return [json.dumps(data).encode()]
        if env.get("REQUEST_METHOD")!="POST" or env.get("HTTP_ORIGIN")!=origin:
            return reply("403 Forbidden",{"error":"Invalid login request"})
        client=os.getenv("GOOGLE_CLIENT_ID")
        if not client:
            return reply("503 Service Unavailable",{"error":"Google login not configured"})
        if path.endswith("/challenge"):
            token,nonce=challenges.issue()
            return reply("200 OK",{"client_id":client,"nonce":nonce},[challenges.cookie(token)])
        try:
            n=int(env.get("CONTENT_LENGTH") or 0)
            if not 0<n<=20000: raise ValueError()
            body=json.loads(env["wsgi.input"].read(n))
            cookie=SimpleCookie(env.get("HTTP_COOKIE",""))
            token=complete_login(challenges,sessions,cookie["__Host-stb_login"].value,body["credential"],verifier=verifier)
        except Exception:
            return reply("401 Unauthorized",{"error":"Google login failed"})
        return reply("200 OK",{"account":True},[sessions.cookie(token),"__Host-stb_login=; Path=/; Secure; HttpOnly; SameSite=Strict; Max-Age=0"])
    return app
