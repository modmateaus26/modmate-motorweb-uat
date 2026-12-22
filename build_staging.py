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

# One-run, sandbox-only verification of the two existing pilot orders.
def audit_sandbox_orders():
    import hashlib, tarfile, tempfile, subprocess, time, io
    from pathlib import Path
    from staging_payment_reconcile import stripe_get
    from ai_build_policy import vehicle_key
    key = os.environ.get('STRIPE_TEST_SECRET_KEY','')
    if not key.startswith(('sk_test_','rk_test_')) or not os.getenv('STRIPE_TEST_WEBHOOK_SECRET','').startswith('whsec_'):
        return
    with closing(connect(path)) as db, db:
        if not db.execute("INSERT INTO pilot_smoke VALUES (?) ON CONFLICT DO NOTHING", ('pilot_fulfill_v2',)).rowcount:
            return
    try:
        target='we_1UpbxH3sSZJFVDmqFtNnlWjh'
        # Sandbox destination and order references verified through the Stripe connector.
        expected = {"unlimited":"9a5245f26b2d1a07d3f33af1d7caf76e42c7e19e6f610b5e9cde39c959afbc21","single":"8396f261a092cf52792eaa2a46a8911e05a869cd93d18c55e73116815820204b"}
        rows=[]
        for event,plate,offer,amount in [('evt_1UpblZ3sSZJFVDmqWsHOz0w6','PILOTGT','single',110),
                                         ('evt_1Upbm43sSZJFVDmqlCwuu5cc','PILOTGTS','unlimited',500)]:
            with closing(connect(path)) as db:
                candidates=db.execute("""SELECT id,sid FROM build_orders JOIN pilot_checkout ON id=oid
                    WHERE plate=? AND state='VIC' AND vin='' AND amount=? AND offer=?""",
                    (plate,amount,offer)).fetchall()
            matches=[sid for oid,sid in candidates if hashlib.sha256(oid.encode()).hexdigest()==expected[offer]]
            if len(matches)!=1:
                print('STB replay no match',offer,flush=True)
                continue
            s=stripe_get('checkout/sessions/'+matches[0])
            if not (s['livemode'] is False and s['mode']=='payment'
                    and s['metadata']['purpose']=='pilot_once' and s['metadata']['offer']==offer
                    and s['payment_status']=='paid' and s['amount_total']==amount and s['currency']=='aud'):
                raise ValueError('Unexpected sandbox payment')
            with closing(connect(path)) as db:
                row = db.execute("""SELECT account,created FROM build_orders JOIN pilot_checkout ON id=oid
                    WHERE oid=? AND sid=? AND plate=? AND state='VIC' AND vin='' AND amount=? AND offer=?""",
                    (s['client_reference_id'],s['id'],plate,amount,offer)).fetchone()
            print('STB replay matched',offer, bool(row), flush=True)
            if row:
                rows.append((event,plate,offer,row[0],row[1],s['id'],s['payment_intent']))
        def inspect(stage):
            for event,plate,offer,account,created,sid,intent in rows:
                with closing(connect(path)) as db:
                    row=db.execute("""SELECT consumed, payment_id FROM build_orders JOIN pilot_checkout
                                ON id=oid WHERE sid=? AND account=?""",(sid, account)).fetchone()
                    reports=db.execute("""SELECT COUNT(*) FROM garage_builds WHERE account_id=?
                        AND state='VIC' AND plate=? AND vin='' AND created_at>=?""",(account,plate,created)).fetchone()[0]
                active=payments.active(account,vehicle_key('VIC',plate))
                print('STB replay ledger',stage,offer,'paid',row[1]==intent,'used',row[0],
                      'reports since order',reports,'active',bool(active and active[1]==offer),flush=True)
        inspect('before')
        if not rows:
            return
        from pilot_site import fulfill_report
        from ai_build_policy import build_request
        from report_catalogue_adapter import report_catalogue
        if os.environ.get('AI_BUILD_MODEL')!='gpt-4.1-mini':
            raise ValueError('Budget guard')
        for event,plate,offer,account,created,sid,intent in rows:
            v=vehicle_key('VIC',plate)
            result=payments.verify(sid,account)
            if result['plate']!=plate or result['offer']!=offer or not staging_checkout_eligibility(v):
                raise PermissionError()
            identity=resolve_pilot_vehicle(v)
            parts=report_catalogue(identity, staging_factory_airbox_fixture=True)
            if len(parts)!=1 or parts[0]['part_number']!='33-2300':
                raise ValueError()
            for goal in ([] if offer=='single' else ['best_value','street']):
                with closing(connect(path)) as db:
                    n=db.execute("""SELECT COUNT(*) FROM garage_builds WHERE account_id=? AND state='VIC'
                        AND plate=? AND vin='' AND created_at>=?""",(account,plate,created)).fetchone()[0]
                if n >= (1 if goal=='best_value' else 2):
                    continue
                if goal=='street':
                    time.sleep(11)
                active=payments.active(account,v)
                if not active or active[1]!=offer or hashlib.sha256(active[0].encode()).hexdigest()!=expected[offer]:
                    raise PermissionError()
                request=build_request(goal,v,identity,50000)
                if len(json.dumps([request['identity'],parts]))>4096:
                    raise ValueError()
                report=fulfill_report(payments,garage,generate_build,account,v,request,parts)
                with closing(connect(path)) as db:
                    saved=db.execute("""SELECT report FROM garage_builds WHERE account_id=? AND state='VIC'
                        AND plate=? AND vin='' AND created_at>=?""",(account,plate,created)).fetchall()
                print('STB replay persisted',offer,goal,any(json.loads(r[0])==report for r in saved),
                      report['parts_total_cents'],flush=True)
            payments.verify(sid,account)
        inspect('fulfilled')
        with tempfile.TemporaryDirectory() as tmp:
            source='https://github.com/stripe/stripe-cli/releases/download/v1.57.0/stripe_1.57.0_linux_x86_64.tar.gz'
            print('STB replay preparing CLI',flush=True)
            with urllib.request.urlopen(source,timeout=35) as resp:
                archive=resp.read(50000000)
            if hashlib.sha256(archive).hexdigest()!='6928521fa1cdffa49948c4aafc56283642b0d8b822ce75db1023686dc6a22458':
                raise ValueError('CLI digest mismatch')
            binary=Path(tmp)/'stripe'
            with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as bundle:
                binary.write_bytes(bundle.extractfile('stripe').read())
            binary.chmod(0o700)
            for stage in ('postsave',):
                for event,plate,offer,*_ in rows:
                    result=subprocess.run([str(binary),'events','resend',event,'--webhook-endpoint='+target,'--confirm'],
                        env={'HOME':tmp,'STRIPE_API_KEY':key},cwd=tmp,capture_output=True,timeout=25)
                    try:
                        res=json.loads(result.stdout)
                    except Exception:
                        res={}
                    err=res.get('error',{})
                    msg=str(err.get('message','')).lower()
                    print('STB replay CLI',offer,result.returncode,'event match',res.get('id')==event,
                        'error',err.get('type'),err.get('code'),'permission', 'permission' in msg,
                        'preexisting','before' in msg,'output',len(result.stdout),len(result.stderr),flush=True)
                time.sleep(6)
                inspect(stage)
    except Exception as exc:
        print('STB replay failure',type(exc).__name__,getattr(exc,'code',None),flush=True)

import threading
threading.Thread(target=audit_sandbox_orders,daemon=True).start()
