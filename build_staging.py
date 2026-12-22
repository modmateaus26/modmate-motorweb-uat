"""Isolated Stripe test checkout staging service; never accepts live keys."""
import os
import json
import urllib.parse
import urllib.request
from account_sessions import Sessions
from garage_store import Garage

def stripe_create(**params):
    key=os.environ.get("STRIPE_TEST_SECRET_KEY","")
    if not key.startswith(("sk_test_","rk_test_")):
        raise RuntimeError("Test Stripe credentials required")
    if params.get("mode") != "payment":
        raise ValueError("Only one-time payments")
    def flatten(value,prefix=""):
        if isinstance(value,dict):
            for k,v in value.items():
                yield from flatten(v,f"{prefix}[{k}]" if prefix else k)
        elif isinstance(value,list):
            for i,v in enumerate(value):
                yield from flatten(v,f"{prefix}[{i}]")
        else:
            yield prefix,str(value)
    req=urllib.request.Request("https://api.stripe.com/v1/checkout/sessions",data=urllib.parse.urlencode(list(flatten(params))).encode(),headers={"Authorization":"Bearer "+key,"Idempotency-Key":"pilot-"+params["client_reference_id"]})
    with urllib.request.urlopen(req,timeout=15) as response:
        result=json.load(response)
    if result.get("livemode") is not False:
        raise RuntimeError("Wrong Stripe environment")
    return result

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
def resolve_motorweb_uat(vehicle):
    from app import TEST_VEHICLES
    expected=TEST_VEHICLES.get((vehicle.state,vehicle.plate))
    if not expected or (vehicle.vin and vehicle.vin!=expected):
        raise ValueError("MotorWeb UAT sample vehicle required")
    query=urllib.parse.urlencode({"vin": vehicle.vin} if vehicle.vin else
                                 {"plate": vehicle.plate, "jurisdiction": vehicle.state})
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
    # The public UAT projection has no documented engine code or manufacturer
    # build sheet. Never promote a free-text engine field to verified fitment.
    return {
        "make": row.get("make"), "model": row.get("model"), "year": row.get("year"),
        "variant": row.get("variant"), "body": row.get("body-style"), "engine": None,
        "engine_description": ({"litres": specs.group(1), "cylinders": int(specs.group(2)),
                                "fuel": specs.group(3)} if specs else None),
        "engine_verification": "Exact code and Australian manufacturer record required",
        "description": description, "source": "MotorWeb UAT",
    }

def resolve_pilot_vehicle(vehicle):
    if vehicle.state=="VIC" and not vehicle.vin and vehicle.plate in ("PILOTGT","PILOTGTS"):
        return {"make":"Toyota","model":"86","year":2015,"engine":"FA20D","body":"coupe","variant":"GT" if vehicle.plate=="PILOTGT" else "GTS","source":"staging pilot fixture"}
    return resolve_motorweb_uat(vehicle)
def staging_checkout_eligibility(vehicle):
    if os.environ.get("AI_BUILD_ENABLED", "").lower() != "true":
        return False
    from report_catalogue_adapter import report_catalogue
    return bool(report_catalogue(resolve_pilot_vehicle(vehicle),staging_factory_airbox_fixture=True))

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

from pilot_payments import OneOff, ORIGIN
from pilot_site import storefront
from staging_auth import wrap_auth
from ai_build_engine import generate_build

payments = OneOff(path, stripe_create, staging_checkout_eligibility)
application = wrap_auth(storefront(sessions, garage, payments, resolve_pilot_vehicle, generate_build),
                        sessions, path, ORIGIN)
print("STB pilot readiness", {
    "test_key": os.getenv("STRIPE_TEST_SECRET_KEY","").startswith(("sk_test_", "rk_test_")),
    "webhook": os.getenv("STRIPE_TEST_WEBHOOK_SECRET","").startswith("whsec_"),
    "ai_enabled": os.getenv("AI_BUILD_ENABLED","").lower()=="true",
    "ai_configured": bool(os.getenv("OPENAI_API_KEY") and os.getenv("AI_BUILD_MODEL")),
}, flush=True)

# Temporary, owner-authorised diagnostics. No grant, customer session or hosted report.
def measure_pilots():
    import tempfile
    from ai_build_policy import vehicle_key, build_request
    from report_catalogue_adapter import report_catalogue
    if os.getenv("AI_BUILD_ENABLED","").lower() != "true" or not os.getenv("OPENAI_API_KEY"):
        return
    with closing(connect(path)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS pilot_smoke (name TEXT PRIMARY KEY)")
        if not db.execute("INSERT INTO pilot_smoke VALUES (?) ON CONFLICT DO NOTHING",
                          ('bounded_ai_configured_v1',)).rowcount:
            return

    def measured(body):
        # Cap even if configured model pricing is unknown. Do not change service configuration.
        allowed = ('gpt-5-mini','gpt-5-nano','gpt-5.4-nano','gpt-4.1-mini','gpt-4.1-nano',
                   'gpt-4o-mini','gpt-4o','gpt-4.1')
        if body['model'] not in allowed:
            raise ValueError('Unconfirmed model pricing')
        print('STB metered model',body['model'],flush=True)
        body['store'] = False
        body['max_completion_tokens'] = 1024
        raw = json.dumps(body).encode()
        if len(raw)>8192:
            raise ValueError('Pilot prompt above budget')
        req = urllib.request.Request('https://api.openai.com/v1/chat/completions',data=raw,
            headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPENAI_API_KEY']})
        with urllib.request.urlopen(req,timeout=24) as res:
            result = json.loads(res.read(262144))
        usage = result['usage']
        print('STB metered AI',variant, int(usage['prompt_tokens']),
              int(usage.get('prompt_tokens_details',{}).get('cached_tokens',0)),int(usage['completion_tokens']),
              result.get('model','').startswith(body['model']),result.get('service_tier','default')=='default',
              'same model',os.getenv('AI_BUILD_MODEL') in ('gpt-5.4-mini',result.get('model')),flush=True)
        return result

    with tempfile.TemporaryDirectory() as folder:
        store=Garage(folder+'/isolated.db')
        for variant,goal in [('GT','best_value'),('GTS','street')]:
            try:
                v=vehicle_key('VIC','PILOT'+variant)
                identity=resolve_pilot_vehicle(v)
                parts=report_catalogue(identity, staging_factory_airbox_fixture=True)
                if len(parts)!=1 or not staging_checkout_eligibility(v):
                    raise ValueError()
                report=generate_build(build_request(goal,v,identity,50000),parts,transport=measured)
                if [p['id'] for p in report['parts']] != ['kn-33-2300-2015-'+variant.lower()]:
                    raise ValueError()
                rid=store.save('fixture',v,report)
                ok=any(r['id']==rid and r['report']==report for r in store.list('fixture'))
                print('STB metered saved',variant,ok,report['parts_total_cents'],flush=True)
            except Exception as exc:
                print('STB metered failed',variant,type(exc).__name__,getattr(exc,'code',None),flush=True)

import threading
threading.Thread(target=measure_pilots,daemon=True).start()
