"""Isolated Stripe test checkout staging service; never accepts live keys."""
import os
import json
import urllib.parse
import urllib.request
from build_routes import build_routes
from account_sessions import Sessions
from garage_store import Garage
from build_orders import Orders
from build_subscriptions import Subscriptions
from staging_payment_reconcile import reconcile
from functools import partial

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
    if env.get("PATH_INFO")=="/preview":
        start("200 OK",[("Content-Type","text/html; charset=utf-8"),("Cache-Control","no-store"),("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'")])
        return [b"""<!doctype html><meta name="viewport" content="width=device-width,initial-scale=1"><title>ShopTheBuild Australia</title><main style="font:18px system-ui;max-width:720px;margin:60px auto;padding:24px"><h1>ShopTheBuild Australia</h1><h2>Build your car with confidence.</h2><p>Vehicle-specific modification plans, Australian parts pricing and fitment-aware recommendations.</p><h3>Coming soon</h3><p>Choose safe power, maximum power or best value. Verified vehicle and supplier coverage is being tested.</p><p>Preview only. Reports, customer purchases and subscriptions are not available here.</p></main>"""]
    if env.get("PATH_INFO")=="/health":
        start("200 OK",[("Content-Type","application/json")])
        return [b'{"status":"running","environment":"test"}']
    start("404 Not Found",[("Content-Type","application/json")])
    return [b'{}']

path=os.environ["DATABASE_URL"]
if not path.startswith(("postgres://","postgresql://")):
    raise RuntimeError("PostgreSQL required for staging")
# Non-customer persistence probe: counts successful application starts.
from build_database import connect
from contextlib import closing
with closing(connect(path)) as db, db:
    db.execute("CREATE TABLE IF NOT EXISTS staging_persistence_probe (id INTEGER PRIMARY KEY, starts BIGINT NOT NULL)")
    count=db.execute("INSERT INTO staging_persistence_probe VALUES (1,1) ON CONFLICT (id) DO UPDATE SET starts=staging_persistence_probe.starts+1 RETURNING starts").fetchone()[0]
print("STB PostgreSQL persistence probe: starts="+str(count),flush=True)
sessions=Sessions(path)
garage=Garage(path)
orders=Orders(path)
subscriptions=Subscriptions(path)
# Synthetic fixture only: exercises entitlement and persistence without live AI or fitment claims.
from build_report_service import create_report
from ai_build_advisor import advisor_input, validate_selection
# UAT lookup adapter. Do not infer missing engine or exact variant.
def resolve_motorweb_uat(vehicle):
    from app import TEST_VEHICLES
    expected=TEST_VEHICLES.get((vehicle.state,vehicle.plate))
    if not expected or (vehicle.vin and vehicle.vin!=expected):
        raise ValueError("MotorWeb UAT sample vehicle required")
    query=urllib.parse.urlencode({"plate":vehicle.plate,"jurisdiction":vehicle.state})
    url="https://modmate-motorweb-uat.onrender.com/api/motorweb/lookup?"+query
    with urllib.request.urlopen(url,timeout=20) as response:
        raw=response.read(262145)
    if len(raw)>262144:
        raise ValueError("Oversized lookup response")
    rows=json.loads(raw).get("vehicles",[])
    if len(rows)!=1 or not isinstance(rows[0],dict):
        raise ValueError("Unambiguous vehicle required")
    row=rows[0]
    import re
    description=row.get("vehicle-description") or ""
    specs=re.search(r"\b(\d+(?:\.\d+)?)L\s+(\d+)cyl\s+(Petrol|Diesel)\b",description,re.I)
    return {"make":row.get("make"),"model":row.get("model"),"year":row.get("year"),"variant":row.get("variant"),"body":row.get("body-style"),"engine":row.get("engine") or None,"engine_description":({"litres":specs.group(1),"cylinders":int(specs.group(2)),"fuel":specs.group(3)} if specs else None),"engine_verification":"exact identifier required" if not row.get("engine") else "provider supplied","description":description,"source":"MotorWeb UAT"}
def fixture_identity(vehicle):
    if (vehicle.state, vehicle.plate, vehicle.vin) != ("VIC", "TEST123", ""):
        raise ValueError("Only the synthetic staging vehicle is supported")
    return {"make":"TEST", "model":"Synthetic fixture", "year":"2020", "engine":"TEST", "body":"TEST"}
def fixture_catalogue(identity):
    return [{"id":"fixture-1","name":"Synthetic test part — not for purchase","price_cents":10000,"category":"test","fitment_verified":True}]
def fixture_generator(request, parts):
    payload=advisor_input(request,parts)
    report=validate_selection(payload,[p["id"] for p in payload["parts"]])
    report["sandbox_fixture"]=True
    report["notice"]="Synthetic staging report only. No real AI, vehicle fitment or purchase recommendation."
    return report
def staging_report(*,account,vehicle,mode,budget_cents,order_id=None):
    return create_report(path=path,account=account,vehicle=vehicle,mode=mode,budget_cents=budget_cents,order_id=order_id,subscription_id=None,subscriptions=subscriptions,garage=garage,resolve_vehicle=fixture_identity,verified_catalogue=fixture_catalogue,generator=fixture_generator)
# Explicit staging-only vehicle identities, never represented as MotorWeb results.
def resolve_pilot_vehicle(vehicle):
    if vehicle.state=="VIC" and not vehicle.vin and vehicle.plate in ("PILOTGT","PILOTGTS"):
        return {"make":"Toyota","model":"86","year":2015,"engine":"FA20D","body":"coupe","variant":"GT" if vehicle.plate=="PILOTGT" else "GTS","source":"staging pilot fixture"}
    return resolve_motorweb_uat(vehicle)
# Real catalogue path remains opt-in.
def verified_staging_report(*,account,vehicle,mode,budget_cents,order_id=None):
    if os.environ.get("AI_BUILD_ENABLED","").lower() != "true":
        raise RuntimeError("Verified AI reports disabled")
    from report_catalogue_adapter import report_catalogue
    from ai_build_engine import generate_build
    return create_report(path=path,account=account,vehicle=vehicle,mode=mode,budget_cents=budget_cents,order_id=order_id,subscription_id=None,subscriptions=subscriptions,garage=garage,resolve_vehicle=resolve_pilot_vehicle,verified_catalogue=partial(report_catalogue,staging_factory_airbox_fixture=True),generator=generate_build)

def staging_checkout_eligibility(vehicle):
    if os.environ.get("AI_BUILD_ENABLED", "").lower() != "true":
        return False
    from report_catalogue_adapter import report_catalogue
    return bool(report_catalogue(resolve_pilot_vehicle(vehicle),staging_factory_airbox_fixture=True))

application=build_routes(fallback,sessions=sessions,garage=garage,orders=orders,stripe_create=stripe_create,origin="https://shopthebuild-build-staging.onrender.com",sandbox=True,report_service=verified_staging_report,checkout_eligibility=staging_checkout_eligibility,payment_reconcile=partial(reconcile,path=path,orders=orders,subscriptions=subscriptions))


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
        q=urllib.parse.parse_qs(env.get("QUERY_STRING",""))
        if q.get("checkout")==["success"] and q.get("order_id") and q.get("session_id"):
            return page("200 OK","<form method='post' action='/account-test/verify'><input type='hidden' name='order_id' value='"+html.escape(q["order_id"][0],quote=True)+"'><input type='hidden' name='session_id' value='"+html.escape(q["session_id"][0],quote=True)+"'><button>Verify account payment</button></form>")
        return page("200 OK","<p><a href='/login'>Sign in or register</a></p><form method='post' action='/logout'><button>Sign out</button></form><p>Use Stripe test card 4242 4242 4242 4242, a future expiry and any three-digit CVC.</p><form method='post' action='/test-checkout'><button name='offer' value='single'>AI Build Report — AUD $1.10</button> <button name='offer' value='monthly'>Unlimited Builds — AUD $5/month</button></form><p>A successful return is not proof of entitlement or webhook processing.</p>")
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

def verify_sandbox_payments():
    key=os.environ.get("STRIPE_TEST_SECRET_KEY","")
    if not key.startswith(("sk_test_","rk_test_")):
        return
    try:
        req=urllib.request.Request("https://api.stripe.com/v1/checkout/sessions?limit=100&status=complete",headers={"Authorization":"Bearer "+key})
        with urllib.request.urlopen(req,timeout=15) as response:
            data=json.load(response)
        for mode,amount in (("payment",110),("subscription",500)):
            matches=[s for s in data.get("data",[]) if s.get("livemode") is False and s.get("metadata",{}).get("purpose")=="sandbox_smoke_test" and s.get("mode")==mode and s.get("amount_total")==amount and s.get("currency")=="aud" and s.get("status")=="complete" and s.get("payment_status")=="paid" and (mode!="subscription" or s.get("subscription"))]
            print("STB sandbox payment "+mode+": "+("PASS paid checkout" if matches else "NOT FOUND in recent completed sessions"),flush=True)
            if mode=="subscription" and matches:
                sid=matches[0]["subscription"]
                if isinstance(sid,str) and sid.startswith("sub_") and sid[4:].isalnum():
                    try:
                        req=urllib.request.Request("https://api.stripe.com/v1/subscriptions/"+sid,headers={"Authorization":"Bearer "+key})
                        with urllib.request.urlopen(req,timeout=10) as response:
                            sub=json.load(response)
                        print("STB sandbox subscription active: "+("PASS" if sub.get("livemode") is False and sub.get("status")=="active" else "NOT ACTIVE"),flush=True)
                    except Exception:
                        print("STB sandbox subscription status unavailable",flush=True)
    except urllib.error.HTTPError as exc:
        print("STB sandbox payment verification HTTP "+str(exc.code),flush=True)
    except Exception:
        print("STB sandbox payment verification unavailable",flush=True)

verify_sandbox_payments()

# Account-bound checkout UI, isolated from the standalone smoke test.
from http.cookies import SimpleCookie
from ai_build_policy import vehicle_key
from build_checkout_service import start_checkout
_previous=application
def application(env,start):
    if env.get("PATH_INFO")=="/" and urllib.parse.parse_qs(env.get("QUERY_STRING","")).get("checkout")==["success"]:
        env=dict(env,PATH_INFO="/account-test/return")
    if env.get("PATH_INFO") not in ("/account-test","/account-test/checkout","/account-test/verify","/account-test/return"):
        return _previous(env,start)
    def page(status,body):
        start(status,[("Content-Type","text/html; charset=utf-8"),("Cache-Control","no-store"),("Referrer-Policy","same-origin"),("Content-Security-Policy","default-src 'none'; form-action 'self'; frame-ancestors 'none'")])
        return [("<h1>Account checkout test</h1><p>Test only. No real charges or reports.</p>"+body).encode()]
    try:
        token=SimpleCookie(env.get("HTTP_COOKIE","")).get("__Host-stb_session")
        account=sessions.account(token.value) if token else None
        if not account: return page("401 Unauthorized","<a href='/login'>Sign in first</a>")
        if env.get("PATH_INFO")=="/account-test/return" and env.get("REQUEST_METHOD")=="GET":
            q=urllib.parse.parse_qs(env.get("QUERY_STRING",""))
            order=html.escape(q["order_id"][0],quote=True)
            session=html.escape(q["session_id"][0],quote=True)
            return page("200 OK","<form method=\'post\' action=\'/account-test/verify\'><input type=\'hidden\' name=\'order_id\' value=\'"+order+"\'><input type=\'hidden\' name=\'session_id\' value=\'"+session+"\'><button>Verify test payment</button></form>")
        if env.get("PATH_INFO")=="/account-test/verify":
            if env.get("REQUEST_METHOD")!="POST" or not (env.get("HTTP_ORIGIN")==_TEST_ORIGIN or (env.get("HTTP_ORIGIN") in (None,"null") and env.get("HTTP_SEC_FETCH_SITE")=="same-origin")): return page("403 Forbidden","Invalid request")
            n=int(env.get("CONTENT_LENGTH") or 0)
            if not 0<n<=4096: raise ValueError()
            q=urllib.parse.parse_qs(env["wsgi.input"].read(n).decode())
            result=reconcile(path=path,account=account,order_id=q["order_id"][0],session_id=q["session_id"][0],orders=orders,subscriptions=subscriptions)
            return page("200 OK","Payment verified for this account: "+html.escape(result["offer"])+"<p>Order ID: "+html.escape(q["order_id"][0])+"</p><a href=\'/report-test\'>Generate AI report</a>")
        if env.get("REQUEST_METHOD")=="GET":
            return page("200 OK","<form method='post' action='/account-test/checkout'><label>Test registration <input name='plate' value='PILOTGT' required></label><label>State <select name='state'><option>VIC</option><option>NSW</option><option>QLD</option><option>SA</option><option>WA</option><option>TAS</option><option>NT</option><option>ACT</option></select></label><button name='offer' value='single'>Test $1.10</button><button name='offer' value='monthly'>Test $5/month</button></form>")
        if env.get("REQUEST_METHOD")!="POST" or not (env.get("HTTP_ORIGIN")==_TEST_ORIGIN or (env.get("HTTP_ORIGIN") in (None,"null") and env.get("HTTP_SEC_FETCH_SITE")=="same-origin")): return page("403 Forbidden","Invalid request")
        n=int(env.get("CONTENT_LENGTH") or 0)
        if not 0<n<=1024: raise ValueError()
        q=urllib.parse.parse_qs(env["wsgi.input"].read(n).decode())
        result=start_checkout(account=account,vehicle=vehicle_key(q["state"][0],q["plate"][0]),offer=q["offer"][0],orders=orders,stripe_create=stripe_create,site_origin=_TEST_ORIGIN,sandbox=True,eligibility=staging_checkout_eligibility)
        url=result["checkout_url"]
        if urllib.parse.urlparse(url).scheme!="https" or urllib.parse.urlparse(url).hostname!="checkout.stripe.com": raise ValueError()
        return page("200 OK","<a rel='noreferrer' href='"+html.escape(url,quote=True)+"'>Continue to Stripe test checkout</a>")
    except Exception:
        return page("400 Bad Request","Unable to start account checkout.")
def render_report(report, plate):
    esc=lambda v: html.escape(str(v),quote=True)
    if report.get("sandbox_fixture"):
        return "<article><h3>Legacy synthetic test — "+esc(plate)+"</h3><p>Not a purchase recommendation.</p></article>"
    heading={"PILOTGT":"2015 Toyota 86 GT","PILOTGTS":"2015 Toyota 86 GTS"}.get(plate,plate)
    cards=[]
    for part in report.get("parts",[]):
        url=str(part.get("price_source",""))
        link="<a href='"+esc(url)+"' rel='noreferrer'>Supplier listing</a>" if urllib.parse.urlparse(url).scheme=="https" else ""
        cards.append("<li><strong>"+esc(part.get("name",""))+"</strong><p>Part "+esc(part.get("part_number",""))+" · A$"+format(part["price_cents"]/100,".2f")+"</p>"+link+"</li>")
    return "<article><h3>"+esc(heading)+"</h3><p>Verified catalogue recommendations</p><ul>"+"".join(cards)+"</ul><strong>Parts total: A$"+format(report.get("parts_total_cents",0)/100,".2f")+"</strong><p>"+esc(report.get("notice",""))+"</p></article>"

# Authenticated browser smoke test for the synthetic report and garage.
_report_previous=application
def application(env,start):
    route=env.get("PATH_INFO")
    if route not in ("/report-test","/report-test/generate","/vehicle-test"):
        return _report_previous(env,start)
    def page(status,body):
        start(status,[("Content-Type","text/html; charset=utf-8"),("Cache-Control","no-store"),("Referrer-Policy","same-origin"),("Content-Security-Policy","default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")])
        return [("<!doctype html><meta name='viewport' content='width=device-width,initial-scale=1'><style>body{font:16px system-ui;background:#f3f5f7;color:#17212c;max-width:900px;margin:40px auto;padding:20px}article,form{background:white;border:1px solid #d9e0e7;border-radius:12px;padding:20px;margin:16px 0}button{background:#17212c;color:white;padding:12px;border:0;border-radius:6px}input,select{padding:8px;margin:6px}pre{white-space:pre-wrap;overflow-wrap:anywhere}a{color:#145da0}</style><h1>ShopTheBuild report test</h1><p>Staging pilot vehicle identities only. Genuine AI reports. No real charges.</p>"+body).encode()]
    token=SimpleCookie(env.get("HTTP_COOKIE","")).get("__Host-stb_session")
    account=sessions.account(token.value) if token else None
    if not account:
        return page("401 Unauthorized","<a href='/login'>Sign in first</a>")
    if route=="/vehicle-test" and env.get("REQUEST_METHOD")=="GET":
        try:
            identity=resolve_motorweb_uat(vehicle_key("QLD","CB03"))
            missing=[k for k in ("make","model","year","engine","body") if not identity.get(k)]
            return page("200 OK","<h2>MotorWeb UAT sample lookup</h2><pre>"+html.escape(json.dumps(identity,indent=2))+"</pre><p>Missing required fields: "+html.escape(", ".join(missing) or "none")+"</p><p>No paid report generated.</p>")
        except Exception:
            return page("503 Service Unavailable","MotorWeb sample lookup unavailable.")
    if env.get("REQUEST_METHOD")=="GET" and route=="/report-test":
        builds=garage.list(account)
        with closing(connect(path)) as db:
            rows=db.execute("SELECT id,state,plate,offer,payment_id IS NOT NULL,consumed FROM build_orders WHERE account=? ORDER BY id",(account,)).fetchall()
        order_summary=[dict(order_id=x[0],state=x[1],plate=x[2],offer=x[3],verified=bool(x[4]),used=bool(x[5])) for x in rows]
        return page("200 OK","<form method='post' action='/report-test/generate'><label>Pilot vehicle <select name='plate'><option>PILOTGT</option><option>PILOTGTS</option></select></label><label>Single-build order ID (optional if one unused payment matches this vehicle) <input name='order_id'></label><button>Generate genuine AI report</button></form><h2>My Garage</h2><pre>"+"</pre>"+"".join(render_report(b["report"],b["plate"]) for b in builds)+"<pre>"+"</pre><h2>My test orders</h2><pre>"+html.escape(json.dumps(order_summary,indent=2))+"</pre>")
    if route!="/report-test/generate" or env.get("REQUEST_METHOD")!="POST" or not (env.get("HTTP_ORIGIN")==_TEST_ORIGIN or (env.get("HTTP_ORIGIN") in (None,"null") and env.get("HTTP_SEC_FETCH_SITE")=="same-origin")):
        return page("403 Forbidden","Invalid request")
    try:
        n=int(env.get("CONTENT_LENGTH") or 0)
        if not 0<n<=4096: raise ValueError("Invalid form")
        q=urllib.parse.parse_qs(env["wsgi.input"].read(n).decode())
        plate=q["plate"][0]
        if plate not in ("PILOTGT","PILOTGTS"): raise ValueError("Invalid pilot")
        order_id=q.get("order_id",[""])[0].strip()
        if not order_id:
            with closing(connect(path)) as db:
                paid=db.execute("SELECT id FROM build_orders WHERE account=? AND state='VIC' AND plate=? AND vin='' AND offer='single' AND payment_id IS NOT NULL AND consumed=0 ORDER BY id",(account,plate)).fetchall()
            if len(paid)==1:
                order_id=paid[0][0]
        result=verified_staging_report(account=account,vehicle=vehicle_key("VIC",plate),mode="best_value",budget_cents=20000,order_id=order_id or None)
        return page("200 OK","<p>Report generated and saved.</p><pre>"+"</pre>"+render_report(result["report"],plate)+"<pre>"+"</pre><a href='/report-test'>View My Garage</a>")
    except PermissionError:
        return page("403 Forbidden","Verified test payment or active subscription for the selected pilot required.")
    except Exception:
        return page("503 Service Unavailable","Report generation unavailable.")
from staging_auth import wrap_auth
application=wrap_auth(application,sessions,path,_TEST_ORIGIN)


# One-shot staging-only API connectivity probe; no customer data or report access.
def verify_openai_once():
    if os.environ.get("AI_BUILD_PROBE") != "true":
        return
    key=os.environ.get("OPENAI_API_KEY")
    model=os.environ.get("AI_BUILD_MODEL")
    if not key or not model:
        print("STB AI probe: missing configuration",flush=True)
        return
    try:
        with closing(connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS staging_ai_probe (id INTEGER PRIMARY KEY)")
            claimed=db.execute("INSERT INTO staging_ai_probe VALUES (1) ON CONFLICT (id) DO NOTHING RETURNING id").fetchone()
        if not claimed:
            return
        payload={"model":model,"messages":[{"role":"user","content":"Reply with OK."}],"max_completion_tokens":16}
        req=urllib.request.Request("https://api.openai.com/v1/chat/completions",data=json.dumps(payload).encode(),headers={"Authorization":"Bearer "+key,"Content-Type":"application/json"},method="POST")
        with urllib.request.urlopen(req,timeout=20) as response:
            data=json.loads(response.read(65536))
        print("STB AI probe: "+("PASS" if data.get("choices") else "FAIL empty response"),flush=True)
    except urllib.error.HTTPError as exc:
        print("STB AI probe: HTTP "+str(exc.code),flush=True)
    except Exception:
        print("STB AI probe: FAIL connection or configuration",flush=True)

verify_openai_once()

# Run offline launch gates on staging startup, without API calls or customer data.
def verify_report_gates():
    import unittest
    import io
    try:
        suite=unittest.defaultTestLoader.loadTestsFromName("test_report_catalogue_adapter")
        result=unittest.TextTestRunner(stream=io.StringIO()).run(suite)
        print("STB catalogue gate: "+("PASS" if result.wasSuccessful() and result.testsRun else "FAIL")+" tests="+str(result.testsRun),flush=True)
    except Exception:
        print("STB catalogue gate: FAIL",flush=True)

verify_report_gates()


# Bounded, staging-only real AI pilot; no customer data or entitlement bypass.
def verify_real_pilot_once():
    if os.environ.get("AI_BUILD_ENABLED","").lower() != "true":
        return
    from ai_build_policy import build_request
    from report_catalogue_adapter import report_catalogue
    from ai_build_engine import generate_build
    for variant in ("GT","GTS"):
        try:
            with closing(connect(path)) as db, db:
                db.execute("CREATE TABLE IF NOT EXISTS staging_real_pilot (variant TEXT PRIMARY KEY)")
                claimed=db.execute("INSERT INTO staging_real_pilot VALUES (?) ON CONFLICT DO NOTHING RETURNING variant",(variant,)).fetchone()
            if not claimed:
                continue
            identity={"make":"Toyota","model":"86","year":2015,"engine":"FA20D","body":"coupe","variant":variant}
            request=build_request("best_value",vehicle_key("VIC","TEST123"),identity,20000)
            parts=report_catalogue(identity)
            if not parts:
                raise ValueError("No verified parts")
            report=generate_build(request,parts)
            print("STB real AI pilot "+variant+": "+("PASS" if report.get("parts") else "FAIL empty selection"),flush=True)
        except Exception as exc:
            print("STB real AI pilot "+variant+": FAIL "+type(exc).__name__,flush=True)

verify_real_pilot_once()


def verify_paid_gts_pilot():
    from staging_payment_reconcile import stripe_get, identifier
    if os.getenv("RENDER_SERVICE_ID") != "srv-dcitu3mk1f9s739dkpfg":
        return
    vehicle = vehicle_key("VIC", "PILOTGTS")
    if not staging_checkout_eligibility(vehicle):
        raise ValueError("eligibility")
    with closing(connect(path)) as db:
        rows = db.execute("""
            SELECT o.id,o.account,o.payment_id,o.consumed FROM build_orders o
            JOIN build_orders gt ON gt.account=o.account
            WHERE gt.state='VIC' AND gt.plate='PILOTGT' AND gt.consumed=1
            AND encode(sha256(convert_to(gt.id,'UTF8')),'hex')=?
            AND o.state='VIC' AND o.plate='PILOTGTS' AND o.vin=''
            AND o.offer='single' AND o.amount=110 AND o.payment_id IS NOT NULL
        """, ("cfb3539483ab0c8768b3b50277c131095c015018d17d182c23c985c9aa2531ce",)).fetchall()
        print("GTS-receipt eligible paid-count", len(rows), flush=True)
        if len(rows)!=1:
            return
        order, account, payment, used = rows[0]
        if not db.execute("SELECT pg_try_advisory_lock(hashtext(?))",(order,)).fetchone()[0]:
            return
        pid = identifier(payment,"pi_")
        p = stripe_get("payment_intents/"+pid)
        if not (p["livemode"] is False and p["status"]=="succeeded" and p["id"]==pid
                and p["currency"]=="aud" and p["amount"]==p["amount_received"]==110
                and p["metadata"]["order_id"]==order and 1797960600 <= p["created"] <= 1797961077):
            print("GTS-receipt intent mismatch",flush=True)
            return
        s, = stripe_get("checkout/sessions?payment_intent="+pid+"&limit=2")["data"]
        if not (s["livemode"] is False and s["payment_intent"]==pid and s["mode"]=="payment"
                and s["status"]=="complete" and s["payment_status"]=="paid"
                and s["currency"]=="aud" and s["amount_total"]==110
                and s["metadata"]["order_id"]==s["client_reference_id"]==order):
            return
        print("GTS-receipt Stripe test paid AUD 110",p["created"],"used",used,flush=True)
        result = None
        if not used:
            result = verified_staging_report(account=account,vehicle=vehicle,mode="best_value",
                                             budget_cents=20000,order_id=order)
        bid, saved = db.execute("""
            SELECT g.id,g.created_at FROM garage_builds g JOIN build_orders o
            ON o.account=g.account_id AND o.state=g.state AND o.plate=g.plate AND o.vin=g.vin
            WHERE o.id=? AND o.consumed=1 AND g.xmin=o.xmin
        """,(order,)).fetchone()
        build, = [b for b in garage.list(account) if b["id"]==bid]
        report = build["report"]
        if result and (result["build_id"]!=bid or result["report"]!=report):
            return
        card = render_report(report, "PILOTGTS")
        print("GTS-receipt redeemed garage", saved, report["parts_total_cents"],
              [part["id"] for part in report["parts"]]==["kn-33-2300-2015-gts"],
              all(t in card for t in ("2015 Toyota 86 GTS","33-2300","A$107.99")),flush=True)

try:
    verify_paid_gts_pilot()
except Exception as exc:
    import traceback
    print("GTS-receipt error",type(exc).__name__,[(f.name,f.lineno) for f in traceback.extract_tb(exc.__traceback__)],flush=True)
