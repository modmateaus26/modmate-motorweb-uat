import io
import json
import time
import hmac
import hashlib
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from functools import partial
from account_sessions import Sessions
from login_challenges import LoginChallenges
from login_routes import login_routes
from build_routes import build_routes
from build_orders import Orders
from build_subscriptions import Subscriptions
from garage_store import Garage
from build_report_service import create_report
from stripe_build_webhook import handle_single

class EndToEnd(unittest.TestCase):
    def test_single_purchase(self):
        with tempfile.TemporaryDirectory() as tmp, patch.dict("os.environ",{"GOOGLE_CLIENT_ID":"fixture-client"}):
            p=str(Path(tmp)/"db")
            sessions, challenges, orders, garage, subs=Sessions(p),LoginChallenges(p),Orders(p),Garage(p),Subscriptions(p)
            origin="https://www.shopthebuild.com.au"
            part={"id":"fixture","price_cents":1000,"fitment_verified":True}
            report=partial(create_report,path=p,subscription_id=None,subscriptions=subs,garage=garage,resolve_vehicle=lambda v:dict(make="Holden",model="Commodore",year=2015,engine="V8",body="sedan"),verified_catalogue=lambda i:[part],generator=lambda r,parts:{"parts":parts})
            app=build_routes(lambda e,s:[],sessions=sessions,garage=garage,orders=orders,stripe_create=lambda **kw:{"url":"https://checkout.stripe.com/test"},origin=origin,report_service=report)
            nonce={}
            app=login_routes(app,challenges=challenges,sessions=sessions,origin=origin,verifier=lambda token,aud:dict(iss="accounts.google.com",aud=aud,nonce=nonce["value"],email_verified=True,sub="fixture-user"))
            def call(path,body=None,cookie=""):
                raw=json.dumps(body).encode() if body is not None else b""
                headers=[]
                def start(status,h): headers.extend([status,h])
                result=json.loads(b"".join(app(dict(PATH_INFO="/api/build/"+path,REQUEST_METHOD="POST" if body is not None else "GET",HTTP_ORIGIN=origin,HTTP_COOKIE=cookie,CONTENT_LENGTH=str(len(raw)),**{"wsgi.input":io.BytesIO(raw)}),start)))
                return headers[0],result,[v.split(";")[0] for k,v in headers[1] if k=="Set-Cookie"]
            status,challenge,cookies=call("login/challenge",{})
            self.assertEqual(status,"200 OK")
            nonce["value"]=challenge["nonce"]
            status,_,cookies=call("login/google",{"credential":"fixture"},cookies[0])
            self.assertEqual(status,"200 OK")
            cookie=cookies[0]
            vehicle={"state":"VIC","plate":"ABC123"}
            status,checkout,_=call("checkout",{"vehicle":vehicle,"offer":"single"},cookie)
            self.assertEqual(status,"200 OK")
            body=dict(vehicle=vehicle,mode="safe_power",budget_cents=10000,order_id=checkout["order_id"])
            self.assertEqual(call("report",body,cookie)[0],"403 Forbidden")
            event=dict(livemode=False,type="payment_intent.succeeded",data={"object":dict(livemode=False,status="succeeded",id="pi_fixture",amount_received=110,currency="aud",metadata={"order_id":checkout["order_id"]})})
            raw=json.dumps(event).encode()
            now=int(time.time())
            sig=hmac.new(b"fixture-secret",str(now).encode()+b"."+raw,hashlib.sha256).hexdigest()
            self.assertTrue(handle_single(raw,f"t={now},v1={sig}","fixture-secret",orders,now=now))
            self.assertEqual(call("report",body,cookie)[0],"200 OK")
            self.assertEqual(call("report",body,cookie)[0],"403 Forbidden")
            self.assertEqual(len(call("garage",cookie=cookie)[1]["builds"]),1)
            self.assertEqual(call("garage")[0],"401 Unauthorized")
