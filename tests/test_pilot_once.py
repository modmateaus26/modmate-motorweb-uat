import hashlib
import hmac
import io
import json
import os
import tempfile
import time
import unittest
from functools import partial
from unittest.mock import patch

from account_sessions import Sessions
from ai_build_engine import generate_build
from ai_build_policy import vehicle_key
from garage_store import Garage
from pilot_payments import ORIGIN, OneOff
from pilot_site import storefront
from test_staging_checkout_eligibility import extract_function


class Demo:
    def __init__(self, path):
        self.path = path
        self.data = {}
        self.created = []
        scope = {'os':os}
        for f in ('staging_checkout_eligibility','resolve_pilot_vehicle'):
            exec(extract_function(f), scope)
        self.store = OneOff(path, self.create, scope['staging_checkout_eligibility'], self.data.__getitem__)
        self.sessions = Sessions(path)
        self.token = self.sessions.issue('pilot')
        self.site = storefront(self.sessions, Garage(path), self.store, scope['resolve_pilot_vehicle'],
                               partial(generate_build, transport=self.transport))

    def transport(self, body):
        part = json.loads(body['messages'][1]['content'])['parts'][0]['id']
        return {'choices':[{'message':{'content':json.dumps({'selected_ids':[part]})}}]}

    def create(self, **params):
        oid = params['client_reference_id']
        sid = 'cs_test_'+oid
        route = 'checkout/sessions/'+sid
        price = params['line_items'][0]['price_data']
        assert params['mode']=='payment' and 'recurring' not in price and price['currency']=='aud'
        self.created.append(price['unit_amount'])
        self.data[route] = dict(id=sid, livemode=False, status='open', payment_status='unpaid',
            currency='aud', amount_total=price['unit_amount'], mode='payment', client_reference_id=oid,
            metadata=params['metadata'], url='https://checkout.stripe.com/'+sid, payment_intent='pi_'+oid)
        self.data[route+'/line_items'] = dict(has_more=False,data=[dict(quantity=1,
            price=dict(price,livemode=False,type='one_time'))])
        return self.data[route]

    def request(self, path, raw=b'', signature='', method='POST', origin=ORIGIN):
        response = []
        body = self.site(dict(PATH_INFO=path,REQUEST_METHOD=method,HTTP_ORIGIN=origin,
            HTTP_COOKIE='__Host-stb_session='+self.token,HTTP_STRIPE_SIGNATURE=signature,
            CONTENT_TYPE='application/json',CONTENT_LENGTH=str(len(raw)), **{'wsgi.input':io.BytesIO(raw)}),
            lambda code, headers:response.extend([int(code.split()[0]),dict(headers)]))
        return (*response,b''.join(body))


@patch.dict(os.environ, AI_BUILD_ENABLED='true', STRIPE_TEST_WEBHOOK_SECRET='whsec_fixture')
class Purchases(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.demo = Demo(folder.name+'/test.db')
        self.v = vehicle_key('VIC','PILOTGTS')

    def test_recovery_and_duplicates(self):
        d = self.demo
        checkout = lambda: d.store.checkout('pilot',self.v,'unlimited')
        first = checkout()
        self.assertEqual(first,checkout())
        sid = first['checkout_url'].split('/')[-1]
        s = d.data['checkout/sessions/'+sid]
        for state in ['open','complete']:
            s.update(status=state)
            with self.assertRaises(PermissionError):
                d.store.verify(sid,'pilot')
        self.assertFalse(d.store.active('pilot', self.v))
        s.update(payment_status='paid')
        with self.assertRaises(PermissionError):
            d.store.verify(sid,'another')
        raw = json.dumps({'livemode':False,'type':'checkout.session.completed','data':{'object':s}}).encode()
        now = str(int(time.time()))
        sig = hmac.new(b'whsec_fixture',now.encode()+b'.'+raw,hashlib.sha256).hexdigest()
        send = lambda data: d.request('/stripe-test/webhook',data,'t='+now+',v1='+sig)[0]
        self.assertEqual(send(raw+b' '),400)
        self.assertEqual([send(raw),send(raw)],[200,200])
        self.assertEqual(checkout(),{'access':True})
        self.assertEqual(d.created,[500])
        d.sessions.revoke(d.token)
        self.assertEqual(d.request('/api/build/garage',method='GET')[0],401)
        d = Demo(d.path)
        self.assertEqual(d.store.active('pilot',self.v)[1],'unlimited')
        self.assertFalse(d.store.active('pilot',vehicle_key('VIC','PILOTGT')))
        self.assertFalse(d.store.active('another',self.v))
        self.assertEqual(len(d.store.history('pilot')),1)
        self.assertEqual(d.request('/api/build/checkout',b'{}',origin='https://example.org')[0],403)

    def test_expired_and_mismatch(self):
        d = self.demo
        single = lambda: d.store.checkout('pilot',self.v,'single')
        first = single()
        s = d.data['checkout/sessions/'+first['checkout_url'].split('/')[-1]]
        s.update(status='expired')
        self.assertEqual(single(),{'expired':True})
        sid = single()['checkout_url'].split('/')[-1]
        s = d.data['checkout/sessions/'+sid]
        s.update(status='complete',payment_status='paid')
        for key,value in [('currency','usd'),('mode','subscription'),('amount_total',500),('livemode',True)]:
            with patch.dict(s,{key:value}),self.assertRaises(PermissionError):
                d.store.verify(sid,'pilot')
        self.assertFalse(d.store.active('pilot',self.v))

    def test_throttle_is_temporary(self):
        with patch('pilot_payments.time') as clock:
            clock.time.side_effect = [100,101,101,110]
            self.assertTrue(self.demo.store.throttle('pilot',10))
            self.assertFalse(self.demo.store.throttle('pilot',10))
            self.assertTrue(self.demo.store.throttle('other',10))
            self.assertTrue(self.demo.store.throttle('pilot',10))


class Metrics(unittest.TestCase):
    def test_gain_evidence(self):
        from pilot_metrics import gain_note
        self.assertIn('No supported',gain_note({'verified_gain_kw':[1,2]}))
        self.assertIn('No supported',gain_note({'verified_gain_kw':[3,1],'gain_source':'fixture'}))
        self.assertIn('1.3–2.7 hp',gain_note({'verified_gain_kw':[1,2],'gain_source':'fixture'}))

    def test_sample_economics(self):
        from pilot_metrics import economics
        from decimal import Decimal
        self.assertEqual(economics(1000,500,'10','20','1'),(Decimal('0.02'),200))
        with self.assertRaises(ValueError):
            economics(0,0,'10','20','1')
