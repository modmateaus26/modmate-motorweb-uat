"""Synthetic commercial journey. Never call providers or send real registration data."""
import copy
import io
import json
import os
import tempfile
import unittest
from unittest.mock import Mock, patch
from build_service import Store
from commercial import Stripe, ORIGIN, PURPOSE, OFFERS
from ai_build_policy import vehicle_key

ROW = dict(vin='A'*17,make='Example',model='Sample',variant='Series',year='2019',
           drivetrain='RWD', **{'engine-code':'ABC123','transmission-code':'MT6','body-style':'coupe'})
PART = dict(id='part1',name='Example pads',manufacturer='Example',part_number='PAD1',category='brakes',
            currency='aud',price_cents=15000,price_source='https://example.org/price',
            fitment_verified=True,fitment_source='https://example.org/fit',verified_at='2026-12-23',
            identity=dict(make='Example',model='Sample',year=2019,engine='ABC123',body='coupe',
                          variant='Series',drivetrain='RWD',transmission='MT6'),
            approved_modes=['street'],approved_states=['VIC'],road_evidence='synthetic',
            stock_verified=True,independently_approved=True,fitment_conditions=[],review_until=2100000000)
BODY = dict(state='VIC',plate='FIX123',offer='single',mode='street',budget=20000,action='checkout')


class FakeStripe:
    def __init__(self):
        self.data = {}

    def create(self, oid, offer):
        sid = 'cs_live_'+oid
        cents,price = OFFERS[offer]
        item = dict(quantity=1,price=dict(currency='aud',unit_amount=cents,id=price,livemode=True,type='one_time'))
        self.data[sid] = dict(id=sid,livemode=True,mode='payment',status='open',payment_status='unpaid',
            url='https://checkout.stripe.com/'+sid,metadata=dict(purpose=PURPOSE,order=oid),
            amount_total=cents,currency='aud',payment_intent='pi_'+oid,client_reference_id=oid,
            line_items=dict(data=[item],has_more=False))
        return self.data[sid]

    def retrieve(self,sid):
        return self.data[sid]


def fixture(path):
    return Store(path, FakeStripe(),lambda reg:dict(ROW),
                 dict(factory=[dict(ROW,market='AU',document_id='example')],parts=[copy.deepcopy(PART)]),
                 lambda request,parts:dict(parts=parts,parts_total_cents=15000,notice='Example only'))


@patch.dict(os.environ,BUILD_SALES_OPEN='true')
class Payments(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.s = fixture(d.name+'/test.db')
        self.p = self.s.ledger.provider

    def buy(self, offer='single'):
        sid = self.s.action('owner',dict(BODY,offer=offer))['url'].split('/')[-1]
        session = self.p.data[sid]
        session.update(status='complete',payment_status='paid')
        return dict(type='checkout.session.completed',livemode=True,data=dict(object=session))

    def prepare_set(self):
        self.s.inventory['parts'].append(dict(PART,id='part2',part_number='C2',price_cents=5000,
                                              name='Example cooling',category='cooling'))
        review = dict(products={'part1':['Example','PAD1'],'part2':['Example','C2']},
                      ids=['part1','part2'], identity=PART['identity'], state='VIC', mode='street',
                      approved=True, review_until=2100000000, compatibility_evidence='test review',
                      road_evidence='test review', reliability_evidence='test review',
                      installation_notes='Test installation only')
        self.s.inventory['combinations']=[review]
        self.s.webhook(self.buy())
        return review

    def test_reviewed_set_adapter_and_history(self):
        from ai_build_engine import generate_build
        self.prepare_set()
        def transport(body):
            prompt = body['messages'][1]['content']
            self.assertNotIn('FIX123',prompt)
            self.assertNotIn(ROW['vin'],prompt)
            self.assertNotIn('test review',prompt)
            self.assertEqual(json.loads(prompt)['approved_sets'],[['part1','part2']])
            return {'choices':[{'message':{'content':'{"selected_ids":["part2","part1"]}'}}]}
        self.s.generate=lambda request,parts:generate_build(request,parts,transport=transport)
        before = self.s.ledger.history('owner')[0]['reference']
        self.s.action('owner',dict(BODY,action='generate'))
        entry = self.s.ledger.history('owner')[0]
        self.assertEqual(entry['reference'],before)
        self.assertEqual(entry['report']['parts_total_cents'],20000)
        self.assertEqual(entry['report']['installation_notes'],'Test installation only')
        self.assertEqual(entry['access'],'used')
        self.assertEqual(self.s.ledger.history('other'),[])

    def test_rejected_combinations_keep_credit(self):
        review=self.prepare_set()
        for change in [dict(state='NSW'),dict(mode='track'),dict(approved=False),dict(review_until=1),
                       dict(identity={}),dict(products={}),dict(ids=['part1','part2','part3']),dict(road_evidence=''),
                       dict(compatibility_evidence=''),dict(reliability_evidence=''),dict(installation_notes='')]:
            with self.subTest(change=change), patch.dict(review,change), self.assertRaises(ValueError):
                self.s.action('owner',dict(BODY,action='generate'))
        for part in self.s.inventory['parts']:
            part['alternative_group']='same'
        with self.assertRaises(ValueError):
            self.s.action('owner',dict(BODY,action='generate'))
        self.assertEqual(self.s.ledger.history('owner')[0]['access'],'paid')

    def test_reprice_and_reject_over_budget(self):
        self.prepare_set()
        self.s.generate=lambda request,parts:dict(parts=[dict(p,price_cents=1) for p in parts],
                                                  parts_total_cents=2)
        with self.assertRaises(ValueError):
            self.s.action('owner',dict(BODY,action='generate',budget=19999))
        self.s.action('owner',dict(BODY,action='generate'))
        self.assertEqual(self.s.ledger.history('owner')[0]['report']['parts_total_cents'],20000)

    def test_checkout_prices_and_idempotency(self):
        for name,amount in [('single',110),('unlimited',500)]:
            client = Stripe()
            client.request=Mock()
            client.create('order',name)
            route,form,key = client.request.call_args.args
            self.assertEqual(route,'checkout/sessions')
            self.assertEqual(key,'build-once-order')
            self.assertEqual(form['mode'],'payment')
            self.assertEqual(OFFERS[name],(amount,form['line_items[0][price]']))
            self.assertNotIn('subscription',str(form))
            self.assertNotIn('FIX123',str(form))

    def test_purchase_isolation_consumption_and_replay(self):
        event=self.buy()
        self.assertTrue(self.s.webhook(event))
        self.assertTrue(self.s.webhook(event))
        self.assertEqual(self.s.ledger.history('other'),[])
        generate=dict(BODY,action='generate')
        with self.assertRaises(PermissionError):
            self.s.action('other',generate)
        with self.assertRaises(PermissionError):
            self.s.action('owner',dict(generate,plate='NEW123'))
        self.s.action('owner',generate)
        self.s.webhook(event)
        with self.assertRaises(PermissionError):
            self.s.action('owner',generate)
        self.assertEqual(len(self.s.ledger.history('owner')),1)
        self.assertEqual(self.s.ledger.history('owner')[0]['access'],'used')

    def test_recovery_retries_interrupted_batch(self):
        for i in range(5):
            self.s.action('owner',dict(BODY,plate='CAR'+str(i)))
        with patch.object(self.p,'retrieve',side_effect=TimeoutError()) as failed:
            with self.assertRaises(TimeoutError):
                self.s.action('owner',dict(action='recover'))
        with patch.object(self.p,'retrieve',wraps=self.p.retrieve) as retry:
            self.assertTrue(self.s.action('owner',dict(action='recover'))['more_pending'])
            self.assertEqual(failed.call_args,retry.call_args_list[0])
            self.assertEqual(retry.call_count,3)

    def test_recovery_reaches_older_orders_without_rechecking_first_batch(self):
        for i in range(7):
            self.s.action('owner',dict(BODY,plate='CAR'+str(i)))
        last = self.p.data[sorted(self.p.data)[-1]]
        last.update(status='complete',payment_status='paid')
        self.p.retrieve = Mock(wraps=self.p.retrieve)
        for more in [True, True, False]:
            result = self.s.action('owner',dict(action='recover'))
            self.assertEqual(result['more_pending'],more)
            self.assertEqual(self.s.action('other',dict(action='recover'))['history'],[])
        self.assertEqual(self.p.retrieve.call_count,7)
        self.assertEqual(len(result['history']),1)
        self.assertEqual(result['history'][0]['access'],'paid')

    def test_missed_return_restores_unlimited(self):
        self.buy('unlimited')
        self.assertEqual(self.s.action('owner',dict(action='recover'))['history'][0]['access'],'paid')
        for _ in range(2):
            self.s.action('owner',dict(BODY,action='generate'))
        self.assertEqual(len(self.s.ledger.history('owner')),2)
        self.assertEqual(self.s.action('owner',BODY)['offer'],'unlimited')
        self.assertEqual(len(self.p.data),1)
        with self.assertRaises(PermissionError):
            self.s.ledger.checkout('owner',vehicle_key('VIC','FIX123','B'*17),'single')

    def test_failed_report_preserves_credit(self):
        self.s.webhook(self.buy())
        self.s.generate=Mock(side_effect=TimeoutError())
        with self.assertRaises(TimeoutError):
            self.s.action('owner',dict(BODY,action='generate'))
        self.assertEqual(self.s.ledger.history('owner')[0]['access'],'paid')

    def test_provider_mismatches_and_delayed_success(self):
        event=self.buy()
        original=event['data']['object']
        sid=original['id']
        for change in [dict(livemode=False),dict(amount_total=500),dict(currency='usd'),
                       dict(mode='subscription'),dict(subscription='sub'),dict(client_reference_id='other')]:
            self.p.data[sid]=dict(original,**change)
            with self.assertRaises(PermissionError):
                self.s.webhook(event)
        self.p.data[sid]=copy.deepcopy(original)
        self.p.data[sid]['line_items']['data'][0]['quantity']=2
        with self.assertRaises(PermissionError):
            self.s.webhook(event)
        self.p.data[sid]=dict(original,payment_status='unpaid')
        with self.assertRaises(RuntimeError):
            self.s.webhook(event)
        self.assertEqual(self.s.ledger.history('owner'),[])
        self.p.data[sid]=original
        event['type']='checkout.session.async_payment_succeeded'
        self.s.webhook(event)
        self.assertEqual(len(self.s.ledger.history('owner')),1)

    def test_no_checkout_on_missing_or_conflicting_evidence(self):
        for field,value in [('approved_states',[]),('stock_verified',False),('review_until',1),
                            ('fitment_conditions',['Factory airbox']),('road_evidence',''),
                            ('independently_approved',False),('approved_modes',['track'])]:
            self.s.inventory['parts']=[dict(PART,**{field:value})]
            with self.assertRaises(PermissionError):
                self.s.action('owner',BODY)
        self.s.inventory['parts']=[PART]
        self.s.lookup=lambda reg:dict(ROW,drivetrain='AWD')
        with self.assertRaises(PermissionError):
            self.s.action('owner',BODY)
        self.assertFalse(self.p.data)

    def test_session_revocation_and_legacy_events(self):
        self.assertFalse(self.s.webhook({'type':'checkout.session.completed','data':{'object':{}}}))
        self.assertTrue(self.s.throttle('owner'))
        self.assertFalse(self.s.throttle('owner'))
        token=self.s.sessions.issue('owner')
        self.assertEqual(self.s.sessions.account(token),'owner')
        self.s.sessions.revoke(token)
        self.assertIsNone(self.s.sessions.account(token))

    def test_closed_account_page(self):
        with patch.dict(os.environ,BUILD_SALES_OPEN='false'):
            for has_records in [True,False]:
                if not has_records:
                    self.s.inventory = {}
                html = b''.join(self.s(dict(PATH_INFO='/builds',REQUEST_METHOD='GET'),lambda *_: None))
                self.assertIn(b'currently closed',html)
                self.assertIn(b'id="recover"',html)
                self.assertNotIn(b'value="single"',html)
                self.assertNotIn(b'value="unlimited"',html)
                self.assertEqual(b'id="build"' in html,has_records)

    def test_closed_gate(self):
        with patch.dict(os.environ,BUILD_SALES_OPEN='false'):
            with self.assertRaises(PermissionError):
                self.s.action('owner',BODY)
        self.assertFalse(self.p.data)

    def test_signed_delivery_and_duplicate_callback_after_restart(self):
        import hashlib, hmac, time, app
        event = self.buy()
        raw = json.dumps(event).encode()
        now = str(int(time.time()))
        sig = hmac.new(b'fixture',now.encode()+b'.'+raw,hashlib.sha256).hexdigest()
        def post(payload):
            response=[]
            env = dict(PATH_INFO=app.WEBHOOK_PATH,REQUEST_METHOD='POST',
                       HTTP_STRIPE_SIGNATURE='t='+now+',v1='+sig,CONTENT_LENGTH=len(payload),
                       **{'wsgi.input':io.BytesIO(payload)})
            app.application(env,lambda code,headers:response.append(int(code[:3])))
            return response[0]
        with patch.dict(os.environ,STRIPE_WEBHOOK_SECRET='fixture'),patch.object(app,'build_store',self.s):
            self.assertEqual(post(raw+b' '),400)
            self.assertEqual(post(raw),200)
            app.build_store=fixture(self.s.ledger.path)
            self.assertEqual(post(raw),200)
            self.assertEqual(len(app.build_store.ledger.history('owner')),1)

    def test_logout_revokes_existing_access(self):
        from customer_auth import wrap_auth
        with patch.dict(os.environ,AUTH0_DOMAIN='example.auth0.com',AUTH0_CLIENT_ID='example',
                        AUTH0_CLIENT_SECRET='fixture'):
            service=wrap_auth(self.s,self.s.sessions,self.s.ledger.path,ORIGIN)
        token=self.s.sessions.issue('owner')
        env=dict(PATH_INFO='/logout',REQUEST_METHOD='POST',HTTP_ORIGIN=ORIGIN,
                 HTTP_COOKIE='__Host-stb_session='+token)
        result=[]
        service(env,lambda status,headers:result.append(status))
        self.assertEqual(result,['303 See Other'])
        self.assertIsNone(self.s.sessions.account(token))

    def test_no_pilot_or_uat_lookups(self):
        import app
        with patch.object(app,'motorweb_active',return_value=True), \
                patch.object(app,'plate_allowlist_enabled',return_value=False), \
                patch.dict(os.environ,BUILD_PROVIDER_FIELDS_CONFIRMED='true',MOTORWEB_BASE_URL=app.DEFAULT_BASE_URL), \
                patch.object(app,'read_vehicles') as lookup:
            self.assertIsNone(app.build_vehicle(vehicle_key('VIC','FIX123')))
            os.environ['MOTORWEB_BASE_URL']=app.DEFAULT_BASE_URL.replace('robot.uat.','robot.')
            self.assertIsNone(app.build_vehicle(vehicle_key('VIC','PILOTGT')))
            lookup.assert_not_called()
