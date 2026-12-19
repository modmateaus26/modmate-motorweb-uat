"""Isolated Stripe test checkout staging service; never accepts live keys."""
import os
import json
import urllib.parse
import urllib.request
from build_routes import build_routes
from account_sessions import Sessions
from garage_store import Garage
from build_orders import Orders

def stripe_create(**params):
    key=os.environ.get("STRIPE_TEST_SECRET_KEY","")
    if not key.startswith(("sk_test_","rk_test_")):
        raise RuntimeError("Test Stripe credentials required")
    def flatten(value,prefix=""):
        if isinstance(value,dict):
            for k,v in value.items():
                yield from flatten(v,f"{prefix}[{k}]" if prefix else k)
        elif isinstance(value,list):
            for i,v in enumerate(value):
                yield from flatten(v,f"{prefix}[{i}]")
        else:
            yield prefix,str(value)
    req=urllib.request.Request("https://api.stripe.com/v1/checkout/sessions",data=urllib.parse.urlencode(list(flatten(params))).encode(),headers={"Authorization":"Bearer "+key})
    with urllib.request.urlopen(req,timeout=15) as response:
        result=json.load(response)
    if result.get("livemode") is not False:
        raise RuntimeError("Wrong Stripe environment")
    return result

def fallback(env,start):
    if env.get("PATH_INFO")=="/health":
        start("200 OK",[("Content-Type","application/json")])
        return [b'{"status":"running","environment":"test"}']
    start("404 Not Found",[("Content-Type","application/json")])
    return [b'{}']

path=os.environ.get("BUILD_DB_PATH","/tmp/build-staging.sqlite")
application=build_routes(fallback,sessions=Sessions(path),garage=Garage(path),orders=Orders(path),stripe_create=stripe_create,origin="https://www.shopthebuild.com.au")


def verify_test_prices():
    key=os.environ.get("STRIPE_TEST_SECRET_KEY","")
    if not key.startswith(("sk_test_","rk_test_")):
        print("STB Stripe verification: missing test credential",flush=True)
        return
    for label,amount,kind in (("SINGLE",110,"one_time"),("MONTHLY",500,"recurring")):
        try:
            price=os.environ["STRIPE_BUILD_"+label+"_PRICE_ID"]
            if not price.startswith("price_") or not price[6:].isalnum():
                raise ValueError("Invalid price identifier")
            req=urllib.request.Request("https://api.stripe.com/v1/prices/"+price,headers={"Authorization":"Bearer "+key})
            with urllib.request.urlopen(req,timeout=10) as response:
                data=json.load(response)
            valid=(data.get("livemode") is False and data.get("active") is True and data.get("currency")=="aud" and data.get("unit_amount")==amount and data.get("type")==kind and (kind!="recurring" or (data.get("recurring") or {}).get("interval")=="month" and (data.get("recurring") or {}).get("interval_count")==1))
            print("STB Stripe verification "+label+": "+("PASS" if valid else "FAIL price attributes"),flush=True)
        except urllib.error.HTTPError as exc:
            print("STB Stripe verification "+label+": HTTP "+str(exc.code),flush=True)
        except Exception:
            print("STB Stripe verification "+label+": FAIL configuration or connection",flush=True)

verify_test_prices()

# Standalone sandbox smoke test; does not grant report entitlements.
import time
import html
import threading
_test_lock=threading.Lock()
_test_last=0
_TEST_ORIGIN="https://shopthebuild-build-staging.onrender.com"
_original_application=application

def application(env,start):
    global _test_last
    route=env.get("PATH_INFO","")
    if route not in ("/","/test-checkout"):
        return _original_application(env,start)
    headers=[("Content-Type","text/html; charset=utf-8"),("Cache-Control","no-store"),("X-Frame-Options","DENY"),("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")]
    def page(status,body):
        start(status,headers)
        return [("<!doctype html><meta name='viewport' content='width=device-width,initial-scale=1'><title>ShopTheBuild sandbox</title><main style='font:18px system-ui;max-width:600px;margin:40px auto;padding:20px'><h1>ShopTheBuild sandbox</h1><p>TEST ONLY — no real charges or report access.</p>"+body+"</main>").encode()]
    if env.get("REQUEST_METHOD")=="GET":
        return page("200 OK","<p>Use Stripe test card 4242 4242 4242 4242, a future expiry and any three-digit CVC.</p><form method='post' action='/test-checkout'><button name='offer' value='single'>AI Build Report — AUD $1.10</button> <button name='offer' value='monthly'>Unlimited Builds — AUD $5/month</button></form><p>A successful return is not proof of entitlement or webhook processing.</p>")
    if route!="/test-checkout" or env.get("REQUEST_METHOD")!="POST" or env.get("HTTP_ORIGIN")!=_TEST_ORIGIN:
        return page("403 Forbidden","Invalid request.")
    try:
        n=int(env.get("CONTENT_LENGTH") or 0)
        if not 0<n<=256: raise ValueError()
        offer=urllib.parse.parse_qs(env["wsgi.input"].read(n).decode()).get("offer",[""])[0]
        if offer not in ("single","monthly"): raise ValueError()
        with _test_lock:
            now=time.monotonic()
            if now-_test_last<10:
                return page("429 Too Many Requests","Please wait ten seconds and return to the test page.")
            _test_last=now
        price=os.environ["STRIPE_BUILD_"+offer.upper()+"_PRICE_ID"]
        session=stripe_create(mode="payment" if offer=="single" else "subscription",line_items=[{"price":price,"quantity":1}],success_url=_TEST_ORIGIN+"/?result=success",cancel_url=_TEST_ORIGIN+"/?result=cancelled",metadata={"purpose":"sandbox_smoke_test"})
        url=session["url"]
        if urllib.parse.urlparse(url).scheme!="https" or urllib.parse.urlparse(url).hostname!="checkout.stripe.com":
            raise ValueError()
        return page("200 OK","<p>Stripe test checkout is ready.</p><p><a rel=\'noreferrer\' href=\'"+html.escape(url,quote=True)+"\'>Continue to Stripe checkout</a></p>")
    except Exception:
        return page("503 Service Unavailable","Sandbox checkout could not start. Return to the test page and contact the administrator.")
