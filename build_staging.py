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
