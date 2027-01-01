"""Synthetic commercial journey. Never call providers or send real registration data."""
import copy
import io
import json
import os
import tempfile
import time
import unittest
from unittest.mock import Mock, patch
from build_database import connect
from build_service import Store
from commercial import (Stripe, StripeAPIError, ORIGIN, PURPOSE, OFFERS,
                        sanitise_log_text, LOG_PREFIX)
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

    def expire(self, sid):
        session = self.data[sid]
        if session['status'] == 'open' and session['payment_status'] != 'paid':
            session['status'] = 'expired'
        return session

    def sessions_for_order(self, oid, created):
        return [session for session in self.data.values()
                if session.get('client_reference_id') == oid
                or (session.get('metadata') or {}).get('order') == oid]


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


class FakeResponse:
    def __init__(self, status, payload=None, headers=None, text=''):
        self.status_code = status
        self._payload = payload
        self.headers = headers or {}
        self.text = text

    def json(self):
        if self._payload is None:
            raise ValueError()
        return self._payload


def pending_order(store, owner='owner'):
    with connect(store.ledger.path) as db:
        return db.execute("""SELECT id,offer,created,sid,phase FROM commercial_orders
            WHERE owner=? AND phase='pending'""", (owner,)).fetchone()


def post_checkout(store, owner, body):
    token = store.sessions.issue(owner)
    payload = json.dumps(body).encode()
    status = []
    raw = b''.join(store(dict(PATH_INFO='/api/builds', REQUEST_METHOD='POST', HTTP_ORIGIN=ORIGIN,
                              HTTP_COOKIE='__Host-stb_session=' + token,
                              CONTENT_TYPE='application/json', CONTENT_LENGTH=len(payload),
                              **{'wsgi.input': io.BytesIO(payload)}),
                         lambda code, headers: status.append(code)))
    return status[0], json.loads(raw.decode())


@patch.dict(os.environ, BUILD_SALES_OPEN='true')
class CheckoutRecovery(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = fixture(folder.name + '/recover.db')
        self.p = self.s.ledger.provider
        self.s.throttle = lambda owner: True

    def test_successful_create_for_both_offers(self):
        for offer, amount in (('single', 110), ('unlimited', 500)):
            store = fixture(self.s.ledger.path + offer)
            result = store.action('owner', dict(BODY, offer=offer, plate='OK' + offer[:3].upper()))
            sid = result['url'].split('/')[-1]
            session = store.ledger.provider.data[sid]
            self.assertEqual(session['amount_total'], amount)
            self.assertEqual(session['currency'], 'aud')
            self.assertEqual(OFFERS[offer][1], session['line_items']['data'][0]['price']['id'])

    def test_retry_same_offer_after_create_failure(self):
        self.p.create = Mock(side_effect=StripeAPIError(403, 'invalid_request_error',
                                                        'resource_missing', 'line_items[0][price]',
                                                        'req_fail', 'No such price'))
        with self.assertRaises(StripeAPIError):
            self.s.action('owner', BODY)
        row = pending_order(self.s)
        self.assertIsNone(row[3])
        self.p.create = FakeStripe.create.__get__(self.p, FakeStripe)
        result = self.s.action('owner', BODY)
        self.assertTrue(result['url'].startswith('https://checkout.stripe.com/'))
        self.assertEqual(len(self.p.data), 1)

    def test_switch_offer_after_failure(self):
        self.p.create = Mock(side_effect=StripeAPIError(400, 'invalid_request_error',
                                                        'parameter_invalid', 'line_items[0][price]',
                                                        'req_switch', 'bad price'))
        with self.assertRaises(StripeAPIError):
            self.s.action('owner', BODY)
        self.p.create = FakeStripe.create.__get__(self.p, FakeStripe)
        result = self.s.action('owner', dict(BODY, offer='unlimited'))
        sid = result['url'].split('/')[-1]
        self.assertEqual(self.p.data[sid]['amount_total'], 500)
        self.assertEqual(len([s for s in self.p.data.values() if s['status'] == 'open']), 1)

    def test_timeout_after_possible_creation_reuses_session(self):
        real_create = self.p.create

        def create_then_timeout(oid, offer):
            real_create(oid, offer)
            raise TimeoutError()

        self.p.create = create_then_timeout
        try:
            first = self.s.action('owner', BODY)
        except TimeoutError:
            first = None
        self.assertEqual(len(self.p.data), 1)
        self.p.create = real_create
        result = first or self.s.action('owner', BODY)
        retried = self.s.action('owner', BODY)
        self.assertEqual(result['url'].split('/')[-1], next(iter(self.p.data)))
        self.assertEqual(retried['url'], result['url'])
        self.assertEqual(len(self.p.data), 1)

        hidden = fixture(self.s.ledger.path + 'hidden-timeout')
        real_create = hidden.ledger.provider.create

        def create_then_timeout(oid, offer):
            real_create(oid, offer)
            raise TimeoutError()

        hidden.ledger.provider.create = create_then_timeout
        hidden.ledger.provider.sessions_for_order = lambda oid, created: []
        with self.assertRaises(TimeoutError):
            hidden.action('owner', dict(BODY, plate='HID123'))
        self.assertEqual(len(hidden.ledger.provider.data), 1)
        hidden.ledger.provider.create = real_create
        hidden.ledger.provider.sessions_for_order = FakeStripe.sessions_for_order.__get__(
            hidden.ledger.provider, FakeStripe)
        recovered = hidden.action('owner', dict(BODY, plate='HID123'))
        self.assertEqual(recovered['url'].split('/')[-1], next(iter(hidden.ledger.provider.data)))
        self.assertEqual(len(hidden.ledger.provider.data), 1)

    def test_old_stuck_order_can_retry_or_switch(self):
        self.p.create = Mock(side_effect=StripeAPIError(401, 'invalid_request_error',
                                                        'api_key_invalid', '', 'req_old',
                                                        'Invalid API Key provided'))
        with self.assertRaises(StripeAPIError):
            self.s.action('owner', BODY)
        oid = pending_order(self.s)[0]
        with connect(self.s.ledger.path) as db, db:
            db.execute('UPDATE commercial_orders SET created=? WHERE id=?',
                       (int(time.time()) - 90000, oid))
        self.p.create = FakeStripe.create.__get__(self.p, FakeStripe)
        switched = self.s.action('owner', dict(BODY, offer='unlimited'))
        self.assertEqual(self.p.data[switched['url'].split('/')[-1]]['amount_total'], 500)

        other = fixture(self.s.ledger.path + 'old-same')
        other.ledger.provider.create = Mock(side_effect=TimeoutError())
        with self.assertRaises(TimeoutError):
            other.action('owner', dict(BODY, plate='OLD123'))
        oid = pending_order(other)[0]
        with connect(other.ledger.path) as db, db:
            db.execute('UPDATE commercial_orders SET created=? WHERE id=?',
                       (int(time.time()) - 90000, oid))
        other.ledger.provider.create = FakeStripe.create.__get__(other.ledger.provider, FakeStripe)
        retried = other.action('owner', dict(BODY, plate='OLD123'))
        self.assertTrue(retried['url'].startswith('https://checkout.stripe.com/'))

    def test_open_session_can_be_resumed_or_safely_switched(self):
        first = self.s.action('owner', BODY)
        resumed = self.s.action('owner', BODY)
        self.assertEqual(first['url'], resumed['url'])
        switched = self.s.action('owner', dict(BODY, offer='unlimited'))
        self.assertNotEqual(first['url'], switched['url'])
        self.assertEqual(self.p.data[first['url'].split('/')[-1]]['status'], 'expired')
        self.assertEqual(self.p.data[switched['url'].split('/')[-1]]['amount_total'], 500)
        self.assertEqual(len([s for s in self.p.data.values() if s['status'] == 'open']), 1)

    def test_paid_order_is_never_replaced(self):
        sid = self.s.action('owner', BODY)['url'].split('/')[-1]
        self.p.data[sid].update(status='complete', payment_status='paid')
        self.s.webhook(dict(type='checkout.session.completed', livemode=True,
                            data=dict(object=self.p.data[sid])))
        result = self.s.action('owner', dict(BODY, offer='unlimited'))
        self.assertEqual(result['phase'], 'paid')
        self.assertEqual(len(self.p.data), 1)

    def test_stripe_http_errors_and_whitespace_key(self):
        client = Stripe()
        payload = {'error': {'type': 'invalid_request_error', 'code': 'resource_missing',
                             'param': 'line_items[0][price]',
                             'message': 'No such price; Invalid API Key provided: rk_live_abc123XYZ'}}
        with patch.dict(os.environ, STRIPE_SECRET_KEY='  rk_live_fixture_key  \n'):
            with patch('commercial.requests.request', return_value=FakeResponse(
                    403, payload, {'Request-Id': 'req_4xx'})) as mocked:
                with self.assertRaises(StripeAPIError) as raised:
                    client.create('a' * 32, 'single')
                self.assertEqual(mocked.call_args.kwargs['headers']['Authorization'],
                                 'Bearer rk_live_fixture_key')
                self.assertEqual(raised.exception.status, 403)
                self.assertEqual(raised.exception.code, 'resource_missing')
                self.assertEqual(raised.exception.param, 'line_items[0][price]')
                self.assertEqual(raised.exception.request_id, 'req_4xx')
                self.assertNotIn('rk_live_', raised.exception.safe_message)
            with patch('commercial.requests.request', return_value=FakeResponse(
                    502, {'error': {'type': 'api_error', 'message': 'upstream'}},
                    {'Request-Id': 'req_5xx'})):
                with self.assertRaises(StripeAPIError) as raised:
                    client.create('b' * 32, 'unlimited')
                self.assertEqual(raised.exception.status, 502)
                self.assertEqual(raised.exception.request_id, 'req_5xx')

    def test_error_response_is_json_500_and_logs_are_redacted(self):
        secret = 'rk_live_should_not_leak_value'
        self.p.create = Mock(side_effect=StripeAPIError(
            403, 'invalid_request_error', 'resource_missing', 'line_items[0][price]', 'req_log',
            'Invalid API Key provided: %s buyer@example.com VIN %s' % (secret, 'A' * 17)))
        captured = io.StringIO()
        with patch('sys.stderr', captured):
            status, body = post_checkout(self.s, 'owner', BODY)
        self.assertEqual(status, '500 Internal Server Error')
        self.assertEqual(body['error'], 'The request could not be completed. Please try again shortly.')
        logged = captured.getvalue()
        self.assertIn(LOG_PREFIX, logged)
        self.assertIn('class=StripeAPIError', logged)
        self.assertIn('status=403', logged)
        self.assertIn('code=resource_missing', logged)
        self.assertIn('param=line_items[0][price]', logged)
        self.assertIn('request_id=req_log', logged)
        self.assertNotIn(secret, logged)
        self.assertNotIn('rk_live_', logged)
        self.assertNotIn('buyer@example.com', logged)
        self.assertNotIn('A' * 17, logged)
        self.assertNotIn('FIX123', logged)
        self.assertNotIn('should_not_leak', logged)
        self.assertNotIn('should_not_leak', sanitise_log_text(secret))

    def test_builds_js_handles_non_json_checkout_failures(self):
        root = os.path.join(os.path.dirname(__file__), '..')
        with open(os.path.join(root, 'builds.js'), encoding='utf-8') as handle:
            source = handle.read()
        self.assertIn('Checkout could not start and you have not been charged. Please try again shortly.', source)
        self.assertIn('response.json()', source)
        self.assertIn('AbortSignal.timeout', source)
        with open(os.path.join(root, 'builds.css'), encoding='utf-8') as handle:
            css = handle.read()
        self.assertIn('#status.error', css)
