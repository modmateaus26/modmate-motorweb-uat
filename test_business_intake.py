import concurrent.futures
import io
import json
import os
import re
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path
from wsgiref.simple_server import make_server
from unittest.mock import patch
from business_intake import (PATH, PLANS, RATE_LIMIT, Store, IntakeError, configure_business_intake, create_intake_app, wrap_business_intake)
from business_intake_preview import create_preview

ORIGIN="https://example.invalid"
def contact(i=0, **overrides):
    return dict(source="contact",name="Dummy Supplier",email="qa@example.invalid",
        enquiry_type="supplier",message=f"Dummy enquiry {i}",request_id=f"qa-request-{i:020d}",honeypot="",**overrides)
def workshop(i=0, **overrides):
    data=dict(source="workshop",plan="featured_founding",business=f"QA Workshop {i}",contact="QA Contact",
              email=f"qa{i}@example.invalid",phone="0400000000",location="Sunshine 3020",
              website="https://example.invalid",specialty="Dyno tuning",details="Local QA only",
              confirmation=True,request_id=f"qa-workshop-{i:020d}",honeypot="")
    data.update(overrides);return data

def request(app,body=None,method="POST",origin=ORIGIN,path=PATH,raw=None,client="127.0.0.1",content_type="application/json"):
    data=json.dumps(body).encode() if raw is None else raw
    env=dict(PATH_INFO=path,REQUEST_METHOD=method,HTTP_ORIGIN=origin,CONTENT_LENGTH=str(len(data)),
             CONTENT_TYPE=content_type,REMOTE_ADDR=client,**{"wsgi.input":io.BytesIO(data)})
    result=[]
    out=b"".join(app(env,lambda status,headers:result.extend([status,dict(headers)])))
    return int(result[0].split()[0]),result[1],json.loads(out) if out else None

class IntakeTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.database=str(Path(self.temp.name)/"qa.sqlite")
        self.store=Store(self.database,"q"*64)
        self.app=create_intake_app(self.store,[ORIGIN])
    def tearDown(self): self.temp.cleanup()
    def test_contact_types(self):
        for i,typ in enumerate(["general","driver","workshop","supplier","catalogue","advertising","business","support"]):
            d=contact(i);d["enquiry_type"]=typ
            code,h,r=request(self.app,d)
            self.assertEqual(code,201);self.assertTrue(r["accepted"]);self.assertRegex(r["reference"],r"^STB-[A-F0-9]{24}$")
            self.assertEqual(h["Cache-Control"],"no-store")
            self.assertEqual(self.store.lookup(r["reference"])["payload"]["enquiry_type"],typ)
            self.assertNotIn("email",r)
    def test_every_plan_pricing_and_no_autoapproval(self):
        for i,plan in enumerate(PLANS):
            d=workshop(i,plan=plan,price_cents=1,approved=True)
            code,_,r=request(self.app,d)
            self.assertEqual(code,201)
            stored=self.store.lookup(r["reference"])
            self.assertEqual(stored["status"],"pending");self.assertIsNone(stored["approved_plan"])
            self.assertNotIn("price_cents",stored["payload"])
            self.assertNotIn("approved",stored["payload"])
            self.assertEqual(self.store.approve(r["reference"]),plan)
        self.assertEqual(PLANS["featured_founding"],(4900,7900))
        self.assertEqual(PLANS["basic"],(0,0))
    def test_idempotency_persists_restart(self):
        d=contact(1);s,_,receipt=request(self.app,d);self.assertEqual(s,201)
        other=Store(self.database,"q"*64);app=create_intake_app(other,[ORIGIN])
        s,_,r=request(app,d);self.assertEqual(s,200);self.assertEqual(r,receipt)
        self.assertEqual(len(other.list_pending()),1)
        d["message"]="Changed content"
        self.assertEqual(request(app,d)[0],409)
    def test_duplicate_new_request_id_is_recorded(self):
        d=contact(0);_,_,r=request(self.app,d);d["request_id"]="different-request-000000000"
        s,_,r2=request(self.app,d);self.assertEqual(s,200);self.assertEqual(r,r2)
        d["message"]="Different after duplicate"
        self.assertEqual(request(self.app,d)[0],409)
        self.assertEqual(len(self.store.list_pending()),1)
    def test_staging_mount_is_opt_in_and_delegates_checkout(self):
        def checkout(env, start):
            start("200 OK", [("Content-Type", "application/json")])
            return [b'{"delegate":"checkout"}']

        with patch.dict(os.environ, {}, clear=True):
            self.assertIs(configure_business_intake(checkout), checkout)

        with patch.dict(os.environ, {
            "BUSINESS_INTAKE_ORIGINS": ORIGIN,
            "BUSINESS_INTAKE_DATABASE": self.database,
            "BUSINESS_INTAKE_RATE_SECRET": "q" * 64,
        }):
            mounted = configure_business_intake(checkout)
        self.assertEqual(request(mounted, contact())[0], 201)
        self.assertEqual(request(mounted, path="/api/checkout")[2], {"delegate": "checkout"})

    def test_origin_preflight_and_private_routes(self):
        code,h,_=request(self.app,method="OPTIONS");self.assertEqual(code,204);self.assertEqual(h["Access-Control-Allow-Origin"],ORIGIN)
        code,h,_=request(self.app,contact(),origin="https://untrusted.invalid");self.assertEqual(code,403);self.assertNotIn("Access-Control-Allow-Origin",h)
        self.assertEqual(request(self.app,path="/admin")[0],404)
        self.assertEqual(request(self.app,method="GET")[0],405)
    def test_validation_errors(self):
        for key,value in [("plan","$1"),("confirmation",False),("phone","abc"),("website","javascript:alert(1)"),("email","not-email"),("business"," "),("details","x"*601),("honeypot","spam"),("specialty","invalid")]:
            with self.subTest(key=key):
                self.assertEqual(request(self.app,workshop(**{key:value}))[0],400)
        self.assertEqual(request(self.app,raw=b"{" )[0],400)
        self.assertEqual(request(self.app,raw=b"x"*16385)[0],413)
        self.assertEqual(request(self.app,contact(),content_type="text/plain")[0],415)
        self.assertEqual(len(self.store.list_pending()),0)
    def test_rate_limit_and_hashed_ip(self):
        for i in range(RATE_LIMIT):
            self.assertEqual(request(self.app,contact(i))[0],201)
        status,headers,_=request(self.app,contact(RATE_LIMIT))
        self.assertEqual(status,429);self.assertIn("Retry-After",headers)
        with self.store.transaction() as db:
            rows=self.store.execute(db,"SELECT client FROM stb_intake_rate").fetchall()
        self.assertTrue(all(re.fullmatch("[a-f0-9]{64}",r[0]) for r in rows))
    def test_founding_limit_under_concurrent_approvals(self):
        refs=[self.store.submit(workshop(i),f"client{i}")[0] for i in range(8)]
        def approve(ref):
            try:return self.store.approve(ref)
            except ValueError:return "exhausted"
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
            results=list(pool.map(approve,refs))
        self.assertEqual(results.count("featured_founding"),5)
        self.assertEqual(results.count("exhausted"),3)
        for ref,result in zip(refs,results):
            state=self.store.lookup(ref)
            if result=="exhausted": self.assertEqual(state["status"],"pending")
            else:self.assertEqual(self.store.approve(ref),"featured_founding")
    def test_same_workshop_cannot_reserve_twice(self):
        ref=self.store.submit(workshop(0), "a")[0]
        self.store.approve(ref)
        duplicate=self.store.submit(workshop(1,business="QA WORKSHOP 0!",location="Sunshine 3020",details="Different"),"b")[0]
        with self.assertRaisesRegex(ValueError,"already has a founding"):
            self.store.approve(duplicate)
    def test_queued_notification_retry_and_no_pii(self):
        ref=self.store.submit(contact(),"a",now=100)[0]
        events=[]
        def fail(*args):raise RuntimeError("mock failure")
        self.assertIs(self.store.notify_one(fail,now=100),False)
        self.assertIsNone(self.store.notify_one(lambda *args:events.append(args),now=159))
        self.assertIs(self.store.notify_one(lambda *args:events.append(args),now=160),True)
        self.assertEqual(events,[(ref,"contact")])
        self.assertIsNone(self.store.notify_one(lambda *args:events.append(args),now=200))
    def test_existing_checkout_routes_delegated_verbatim(self):
        calls=[]
        def existing(env,start):
            calls.append(env["PATH_INFO"]);start("200 OK",[("Content-Type","text/plain")]);return [b"original"]
        wrapped=wrap_business_intake(existing,self.app)
        for route in ["/builds","/api/report-unlock","/api/create-merch-checkout-session","/stripe-test/webhook","/health"]:
            statuses=[];response=wrapped({"PATH_INFO":route},lambda s,h:statuses.append(s))
            self.assertEqual(response,[b"original"]);self.assertEqual(statuses,["200 OK"])
        self.assertEqual(len(calls),5)
        self.assertEqual(request(wrapped,contact())[0],201)
        self.assertEqual(len(calls),5)
    def test_local_real_http_roundtrip(self):
        server=make_server("127.0.0.1",0,lambda e,s:[])
        port=server.server_port
        server.set_app(create_preview(port,self.database))
        thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
        base=f"http://127.0.0.1:{port}"
        try:
            with urllib.request.urlopen(base+"/business-intake-config.js") as r:
                self.assertIn(PATH,r.read().decode())
            req=urllib.request.Request(base+PATH,json.dumps(workshop()).encode(),{"Origin":base,"Content-Type":"application/json"})
            with urllib.request.urlopen(req) as r:
                self.assertEqual(r.status,201); receipt=json.load(r)
            self.assertEqual(self.store.lookup(receipt["reference"])["status"],"pending")
        finally:
            server.shutdown();server.server_close();thread.join()

if __name__=="__main__":unittest.main()
