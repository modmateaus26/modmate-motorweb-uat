"""AI-guidance checkout: any MotorWeb identity can buy a labelled report."""
import io
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from ai_build_engine import generate_guidance
from ai_build_policy import AI_GUIDANCE_NOTICE, vehicle_key
from build_service import Store
from test_commercial import BODY, FakeStripe, PART, fixture


GUIDANCE_ROW = dict(vin='C'*17, make='Holden', model='Commodore', year='2015',
                    variant='SS', **{'body-style': 'sedan'})


def guidance_store(path, lookup=None, inventory=None):
    def produce(request, parts):
        return dict(summary='Street plan for this vehicle.',
                    recommendations=[dict(title='Intake', detail='Confirm the filter housing before ordering.')],
                    parts=[], parts_total_cents=0)
    return Store(path, FakeStripe(), lookup or (lambda reg: dict(GUIDANCE_ROW)),
                 inventory if inventory is not None else {}, produce)


def html(store):
    return b''.join(store(dict(PATH_INFO='/builds', REQUEST_METHOD='GET'), lambda *_: None))


@patch.dict(os.environ, BUILD_SALES_OPEN='true', BUILD_AI_GUIDANCE_MODE='true')
class GuidanceCheckout(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.s = guidance_store(folder.name + '/guidance.db')

    def test_any_motorweb_vehicle_can_checkout_with_empty_inventory(self):
        self.assertEqual(self.s.inventory, {})
        for offer in ('single', 'unlimited'):
            result = self.s.action('owner', dict(BODY, offer=offer, plate='NEW' + offer[:3].upper()))
            self.assertTrue(result['url'].startswith('https://checkout.stripe.com/'))
        self.assertEqual(len(self.s.ledger.provider.data), 2)
        amounts = {session['amount_total'] for session in self.s.ledger.provider.data.values()}
        self.assertEqual(amounts, {110, 500})

    def test_missing_motorweb_identity_fields_cannot_checkout(self):
        for field in ('make', 'model', 'year', 'variant', 'body-style'):
            self.s.lookup = lambda reg, field=field: dict(GUIDANCE_ROW, **{field: ''})
            with self.assertRaises(PermissionError):
                self.s.action('owner', BODY)
        self.assertFalse(self.s.ledger.provider.data)

    def test_builds_page_labels_ai_generated_guidance(self):
        page = html(self.s)
        self.assertGreaterEqual(page.count(b'AI-generated build guidance'), 2)
        self.assertIn(b'not independently verified fitment', page)
        self.assertIn(b'workshop or parts supplier before ordering', page)
        self.assertIn(b'value="single"', page)
        self.assertIn(b'value="unlimited"', page)
        self.assertNotIn(b'reviewed vehicle and part records', page)

    def test_generated_report_carries_guidance_disclaimer(self):
        sid = self.s.action('owner', BODY)['url'].split('/')[-1]
        self.s.ledger.provider.data[sid].update(status='complete', payment_status='paid')
        self.s.webhook(dict(type='checkout.session.completed', livemode=True,
                            data=dict(object=self.s.ledger.provider.data[sid])))
        report = self.s.action('owner', dict(BODY, action='generate'))
        self.assertTrue(report['guidance_mode'])
        self.assertEqual(report['notice'], AI_GUIDANCE_NOTICE)
        self.assertIn('AI-generated build guidance', report['notice'])
        self.assertEqual(report['identity']['make'], 'Holden')
        self.assertEqual(report['identity']['body'], 'sedan')
        saved = self.s.ledger.history('owner')[0]['report']
        self.assertEqual(saved['notice'], AI_GUIDANCE_NOTICE)
        self.assertTrue(saved['guidance_mode'])

    def test_reviewed_inventory_still_used_when_it_matches(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = fixture(folder.name + '/reviewed.db')
        result = store.action('owner', BODY)
        self.assertTrue(result['url'].startswith('https://checkout.stripe.com/'))
        sid = result['url'].split('/')[-1]
        store.ledger.provider.data[sid].update(status='complete', payment_status='paid')
        store.webhook(dict(type='checkout.session.completed', livemode=True,
                           data=dict(object=store.ledger.provider.data[sid])))
        report = store.action('owner', dict(BODY, action='generate'))
        self.assertEqual(report['parts'][0]['id'], PART['id'])
        self.assertNotEqual(report.get('guidance_mode'), True)

    def test_unmatched_reviewed_inventory_falls_back_to_guidance(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = fixture(folder.name + '/mixed.db')
        store.lookup = lambda reg: dict(GUIDANCE_ROW)
        store.generate = lambda request, parts: dict(
            summary='Guidance after no reviewed match.',
            recommendations=[dict(title='Brakes', detail='Ask the workshop to confirm pad shape.')],
            parts=[], parts_total_cents=0)
        sid = store.action('owner', BODY)['url'].split('/')[-1]
        store.ledger.provider.data[sid].update(status='complete', payment_status='paid')
        store.webhook(dict(type='checkout.session.completed', livemode=True,
                           data=dict(object=store.ledger.provider.data[sid])))
        report = store.action('owner', dict(BODY, action='generate'))
        self.assertTrue(report['guidance_mode'])
        self.assertEqual(report['notice'], AI_GUIDANCE_NOTICE)

    def test_signed_out_account_and_origin_checks_remain(self):
        status = []
        body = b''.join(self.s(dict(PATH_INFO='/api/builds', REQUEST_METHOD='GET'),
                               lambda code, headers: status.append(code)))
        self.assertEqual(status, ['401 Unauthorized'])
        self.assertIn(b'Sign in first', body)
        token = self.s.sessions.issue('owner')
        payload = json.dumps(BODY).encode()
        denied = []
        self.s(dict(PATH_INFO='/api/builds', REQUEST_METHOD='POST', HTTP_ORIGIN='https://evil.example',
                    HTTP_COOKIE='__Host-stb_session=' + token, CONTENT_TYPE='application/json',
                    CONTENT_LENGTH=len(payload), **{'wsgi.input': io.BytesIO(payload)}),
               lambda code, headers: denied.append(code))
        self.assertEqual(denied, ['403 Forbidden'])
        self.assertFalse(self.s.ledger.provider.data)

    def test_webhook_still_requires_live_matching_purpose(self):
        self.assertFalse(self.s.webhook({'type': 'checkout.session.completed', 'data': {'object': {}}}))
        sid = self.s.action('owner', BODY)['url'].split('/')[-1]
        session = self.s.ledger.provider.data[sid]
        session.update(status='complete', payment_status='paid')
        with self.assertRaises(PermissionError):
            self.s.webhook(dict(type='checkout.session.completed', livemode=False,
                                data=dict(object=session)))

    def test_lookup_without_confirmed_provider_fields(self):
        import app
        sample = dict(GUIDANCE_ROW, **{'engine-code': '', 'transmission-code': '', 'drivetrain': ''})
        with patch.object(app, 'motorweb_active', return_value=True), \
                patch.object(app, 'plate_allowlist_enabled', return_value=False), \
                patch.object(app, 'motorweb_base_url',
                             return_value='https://robot.motorweb.com.au/b2b/autodescription/generate/xml/1.1'), \
                patch.dict(os.environ, BUILD_PROVIDER_FIELDS_CONFIRMED='', BUILD_AI_GUIDANCE_MODE='true'), \
                patch.object(app, 'read_vehicles', return_value=[sample]) as lookup:
            os.environ.pop('BUILD_PROVIDER_FIELDS_CONFIRMED', None)
            record = app.build_vehicle(vehicle_key('NSW', 'ABC123'))
        self.assertEqual(record['make'], 'Holden')
        self.assertEqual(record['body-style'], 'sedan')
        lookup.assert_called_once()

    def test_guidance_generation_payload_is_labelled(self):
        def transport(body):
            user = json.loads(body['messages'][1]['content'])
            self.assertNotIn('vin', json.dumps(user).lower())
            self.assertNotIn('ABC123', json.dumps(user))
            self.assertIn('AI-generated build guidance only', body['messages'][0]['content'])
            return {'choices': [{'message': {'content': json.dumps({
                'summary': 'Keep the car reliable.',
                'recommendations': [{'title': 'Service', 'detail': 'Start with fluids and inspection.'}],
            })}}]}
        request = dict(mode='street', budget_cents=20000, currency='aud',
                       identity=dict(make='Holden', model='Commodore', year=2015,
                                     variant='SS', body='sedan'),
                       vehicle=vehicle_key('NSW', 'ABC123', 'C'*17))
        report = generate_guidance(request, transport=transport)
        self.assertEqual(report['notice'], AI_GUIDANCE_NOTICE)
        self.assertTrue(report['guidance_mode'])
        self.assertEqual(report['parts'], [])


class GuidanceDisabled(unittest.TestCase):
    def test_empty_inventory_still_blocks_without_guidance_flag(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        store = guidance_store(folder.name + '/closed.db')
        with patch.dict(os.environ, BUILD_SALES_OPEN='true', BUILD_AI_GUIDANCE_MODE='false'):
            with self.assertRaises(PermissionError):
                store.action('owner', BODY)
        self.assertFalse(store.ledger.provider.data)

    def test_lookup_still_requires_confirmed_fields_without_guidance_flag(self):
        import app
        with patch.object(app, 'motorweb_active', return_value=True), \
                patch.object(app, 'plate_allowlist_enabled', return_value=False), \
                patch.object(app, 'motorweb_base_url',
                             return_value='https://robot.motorweb.com.au/b2b/autodescription/generate/xml/1.1'), \
                patch.dict(os.environ, BUILD_AI_GUIDANCE_MODE='false'), \
                patch.object(app, 'read_vehicles') as lookup:
            os.environ.pop('BUILD_PROVIDER_FIELDS_CONFIRMED', None)
            self.assertIsNone(app.build_vehicle(vehicle_key('VIC', 'FIX123')))
            lookup.assert_not_called()
