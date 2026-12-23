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

# Temporary staging measurement. Synthetic data only, no HTTP entry point.
def measure_complex():
    from ai_build_policy import vehicle_key, build_request
    if (os.getenv('RENDER_SERVICE_ID') != 'srv-dcitu3mk1f9s739dkpfg'
            or os.getenv('AI_BUILD_MODEL') != 'gpt-4.1-mini'
            or os.getenv('AI_BUILD_ENABLED','').lower() != 'true'
            or not os.getenv('OPENAI_API_KEY')):
        print('STB complex skipped',flush=True)
        return
    with closing(connect(path)) as db, db:
        if not db.execute("INSERT INTO pilot_smoke VALUES (?) ON CONFLICT DO NOTHING",
                          ('complex_3_v3',)).rowcount:
            return
    v=vehicle_key('VIC','PILOTGTS')
    identity=resolve_pilot_vehicle(v)
    names=['Road pad set','Track-only pad set, unsuitable cold','Fresh compatible brake fluid',
           'Street tyres','Circuit slicks, track only','Cooling inspection','Alignment',
           'Oil service','Unverified tune','Oiled filter, road legality unconfirmed']
    prices=[20000,27000,4500,52000,65000,8500,12000,10000,30000,10799]
    parts=[dict(id=str(i),name=name,price_cents=prices[i],fitment_verified=i!=8)
           for i,name in enumerate(names)]
    for i in (0,1,3,4):
        parts[i]['alternative_group']='pads' if i<2 else 'tyres'
        parts[i]['approved_modes']=['track'] if i in (1,4) else ['street','safe_power']
    parts[9]['approved_modes']=[]
    def measured(body):
        body.update(store=False,max_completion_tokens=256,service_tier='default')
        raw=json.dumps(body).encode()
        if len(raw)>4096 or body['model']!='gpt-4.1-mini':
            raise ValueError()
        req=urllib.request.Request('https://api.openai.com/v1/chat/completions',data=raw,
            headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['OPENAI_API_KEY']})
        with urllib.request.urlopen(req,timeout=15) as res:
            result=json.loads(res.read(262144))
        usage=result['usage']
        print('STB complex tokens',goal,int(usage['prompt_tokens']),int(usage['completion_tokens']),flush=True)
        return result
    for goal in ['street','safe_power','track']:
        try:
            report=generate_build(build_request(goal,v,identity,95000),parts,transport=measured)
            print('STB complex selected',goal,[p['id'] for p in report['parts']],report['parts_total_cents'],flush=True)
        except Exception as error:
            reason = str(error) if str(error) in ('Parts exceed budget','Duplicate parts','Unverified part','Invalid selection') else type(error).__name__
            print('STB complex failed',goal,reason,flush=True)

import threading
threading.Thread(target=measure_complex,daemon=True).start()
