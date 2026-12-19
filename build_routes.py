"""Development WSGI routes for account session, garage and checkout."""
import json
from http.cookies import SimpleCookie, CookieError
from ai_build_policy import vehicle_key
from build_checkout_service import start_checkout

def build_routes(fallback, *, sessions, garage, orders, stripe_create, origin, report_service=None, payment_reconcile=None, sandbox=False, checkout_service=None):
    def application(env,start):
        path=env.get("PATH_INFO","")
        if not path.startswith("/api/build/"):
            return fallback(env,start)
        def reply(status,value):
            start(status,[("Content-Type","application/json"),("Cache-Control","no-store")])
            return [json.dumps(value).encode()]
        cookie=SimpleCookie()
        try:
            cookie.load(env.get("HTTP_COOKIE",""))
            token=cookie.get("__Host-stb_session")
            account=sessions.account(token.value) if token else None
        except CookieError:
            account=None
        method=env.get("REQUEST_METHOD")
        if path=="/api/build/session" and method=="GET":
            return reply("200 OK",{"account":bool(account)})
        if not account:
            return reply("401 Unauthorized",{"error":"Sign in required"})
        if path=="/api/build/garage" and method=="GET":
            return reply("200 OK",{"builds":garage.list(account)})
        if path=="/api/build/checkout/verify" and method=="POST" and sandbox and payment_reconcile is not None:
            if env.get("HTTP_ORIGIN")!=origin:
                return reply("403 Forbidden",{"error":"Invalid origin"})
            try:
                n=int(env.get("CONTENT_LENGTH") or 0)
                if not 0<n<=4096: raise ValueError()
                body=json.loads(env["wsgi.input"].read(n))
                result=payment_reconcile(account=account,order_id=body["order_id"],session_id=body["session_id"])
                return reply("200 OK",result)
            except PermissionError:
                return reply("403 Forbidden",{"error":"Payment not verified"})
            except (ValueError,KeyError,TypeError,AttributeError):
                return reply("400 Bad Request",{"error":"Invalid verification request"})
            except Exception:
                return reply("503 Service Unavailable",{"error":"Verification unavailable"})
        if path=="/api/build/report" and method=="POST":
            if env.get("HTTP_ORIGIN")!=origin:
                return reply("403 Forbidden",{"error":"Invalid origin"})
            if report_service is None:
                return reply("503 Service Unavailable",{"error":"Reports unavailable"})
            try:
                n=int(env.get("CONTENT_LENGTH") or 0)
                if not 0<n<=16384: raise ValueError()
                body=json.loads(env["wsgi.input"].read(n))
                v=body["vehicle"]
                result=report_service(account=account,vehicle=vehicle_key(v["state"],v["plate"],v.get("vin","")),mode=body["mode"],budget_cents=body["budget_cents"],order_id=body.get("order_id"))
                return reply("200 OK",result)
            except PermissionError:
                return reply("403 Forbidden",{"error":"Report entitlement required"})
            except (ValueError,KeyError,TypeError,AttributeError):
                return reply("400 Bad Request",{"error":"Invalid report request"})
            except Exception:
                return reply("503 Service Unavailable",{"error":"Report unavailable"})
        if path=="/api/build/checkout" and method=="POST":
            if env.get("HTTP_ORIGIN")!=origin:
                return reply("403 Forbidden",{"error":"Invalid origin"})
            try:
                n=int(env.get("CONTENT_LENGTH") or 0)
                if not 0<n<=16384: raise ValueError()
                body=json.loads(env["wsgi.input"].read(n))
                v=body["vehicle"]
                if checkout_service:
                    result=checkout_service(account,vehicle_key(v["state"],v["plate"],v.get("vin","")),body)
                    if not result:
                        return reply("422 Unprocessable Entity",{"error":"No verified parts for this exact vehicle within budget. Checkout was not opened."})
                else:
                    result=start_checkout(account=account,vehicle=vehicle_key(v["state"],v["plate"],v.get("vin","")),offer=body["offer"],orders=orders,stripe_create=stripe_create,site_origin=origin,sandbox=sandbox)
                return reply("200 OK",result)
            except (ValueError,KeyError,TypeError,AttributeError):
                return reply("400 Bad Request",{"error":"Invalid checkout request"})
            except Exception:
                return reply("503 Service Unavailable",{"error":"Checkout unavailable"})
        return reply("404 Not Found",{"error":"Unknown build endpoint"})
    return application
