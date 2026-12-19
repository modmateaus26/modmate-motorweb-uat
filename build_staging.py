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
