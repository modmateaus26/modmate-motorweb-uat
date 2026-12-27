"""Behaviour tests for the MotorWeb WSGI app. No live MotorWeb calls."""
import hashlib
import hmac
import io
import json
import os
import ssl
import time
import threading
import unittest
import urllib.error
import urllib.parse
from unittest.mock import patch

import app
import merch

TRACKED = (
    'MOTORWEB_BASE_URL',
    'MOTORWEB_P12_BASE64',
    'MOTORWEB_P12_PASSWORD',
    'MOTORWEB_UAT_P12_BASE64',
    'MOTORWEB_UAT_PASSWORD',
    'MOTORWEB_ENABLED',
    'PLATE_ALLOWLIST_ENABLED',
    'LOOKUP_RATE_LIMIT_PER_MINUTE',
    'PAYWALL_ENABLED',
    'STRIPE_SECRET_KEY',
    'STRIPE_WEBHOOK_SECRET',
    'STRIPE_PRICE_AUD',
    'FREE_LOOKUP_DAILY_LIMIT',
    'MERCH_ENABLED',
    'PRINTFUL_API_TOKEN',
)
SAMPLE_XML = b'''<?xml version="1.0"?>
<auto-description>
  <vehicle>
    <make>Holden</make>
    <model>Commodore</model>
    <year>2015</year>
    <variant>SS</variant>
    <vehicle-description>Holden Commodore SS</vehicle-description>
    <body-style>sedan</body-style>
  </vehicle>
</auto-description>
'''


class FakeResponse:
    def __init__(self, data):
        self._data = data

    def read(self, _n):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def call(path, query='', method='GET', origin='', extra=None):
    captured = {}

    def start(status, headers):
        captured['status'] = status
        captured['headers'] = headers

    environ = {
        'PATH_INFO': path,
        'REQUEST_METHOD': method,
        'QUERY_STRING': query,
        'REMOTE_ADDR': '127.0.0.1',
    }
    if origin:
        environ['HTTP_ORIGIN'] = origin
    if extra:
        environ.update(extra)
    body = b''.join(app.application(environ, start))
    headers = {key: value for key, value in captured['headers']}
    return captured['status'], headers, body


class AppTests(unittest.TestCase):
    def setUp(self):
        self._saved = {key: os.environ.get(key) for key in TRACKED}
        for key in TRACKED:
            os.environ.pop(key, None)
        app.clear_rate_limits()
        app.clear_paywall_state()
        app.lookup.cache_clear()
        app.client_context.cache_clear()

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        app.clear_rate_limits()
        app.clear_paywall_state()
        app.lookup.cache_clear()
        app.client_context.cache_clear()

    def test_health_and_lookup_without_certificate(self):
        status, headers, body = call('/health')
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Content-Type'], 'application/json')
        self.assertEqual(json.loads(body), {'status': 'running', 'motorweb': 'inactive'})
        status, _, body = call('/api/motorweb/lookup', 'plate=CB03&jurisdiction=QLD')
        self.assertEqual(status, '503 Service Unavailable')
        self.assertEqual(json.loads(body), {'error': 'lookup not yet enabled'})
        status, _, body = call('/api/motorweb/lookup')
        self.assertEqual(status, '503 Service Unavailable')
        self.assertEqual(json.loads(body), {'error': 'lookup not yet enabled'})

    def test_disabled_flag_hides_configured_secrets(self):
        os.environ['MOTORWEB_ENABLED'] = 'false'
        os.environ['MOTORWEB_P12_BASE64'] = 'QUJDRA=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'super-secret-password'
        status, _, body = call('/health')
        text = body.decode()
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body)['motorweb'], 'inactive')
        self.assertNotIn('super-secret-password', text)
        self.assertNotIn('QUJDRA', text)
        status, _, body = call('/api/motorweb/lookup', 'vin=6G1FF4EP0FL101726')
        self.assertEqual(json.loads(body), {'error': 'lookup not yet enabled'})
        self.assertNotIn('super-secret-password', body.decode())

    def test_missing_password_or_certificate_is_inactive(self):
        os.environ['MOTORWEB_P12_BASE64'] = 'QUJDRA=='
        self.assertIsNone(app.credentials())
        self.assertFalse(app.motorweb_active())
        os.environ['MOTORWEB_P12_PASSWORD'] = '   '
        self.assertIsNone(app.credentials())
        os.environ.pop('MOTORWEB_P12_BASE64')
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        self.assertIsNone(app.credentials())

    def test_certificate_variable_fallback_and_override(self):
        os.environ['MOTORWEB_UAT_P12_BASE64'] = 'b2xk'
        os.environ['MOTORWEB_UAT_PASSWORD'] = 'old-pass'
        self.assertEqual(app.credentials(), ('b2xk', 'old-pass'))
        self.assertTrue(app.motorweb_active())
        os.environ['MOTORWEB_P12_BASE64'] = 'bmV3'
        self.assertEqual(app.credentials(), ('bmV3', 'old-pass'))
        os.environ['MOTORWEB_P12_PASSWORD'] = 'new-pass'
        self.assertEqual(app.credentials(), ('bmV3', 'new-pass'))
        _, _, body = call('/health')
        self.assertEqual(json.loads(body)['motorweb'], 'active')
        self.assertNotIn('new-pass', body.decode())
        self.assertNotIn('bmV3', body.decode())

    def test_allowlist_stays_on_by_default(self):
        os.environ['MOTORWEB_UAT_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_UAT_PASSWORD'] = 'pw'
        status, _, body = call('/api/motorweb/lookup', 'plate=ABC123&jurisdiction=NSW')
        self.assertEqual(status, '400 Bad Request')
        self.assertEqual(json.loads(body), {'error': 'Use a MotorWeb test vehicle, such as QLD CB03.'})
        status, _, body = call('/api/motorweb/lookup', 'plate=cb03&jurisdiction=qld')
        self.assertEqual(status, '400 Bad Request')

    def test_allowlist_can_be_disabled(self):
        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        os.environ['PLATE_ALLOWLIST_ENABLED'] = 'false'
        os.environ['MOTORWEB_BASE_URL'] = 'https://robot.motorweb.com.au/b2b/autodescription/generate/xml/1.1'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)) as urlopen:
            status, _, body = call('/api/motorweb/lookup', 'plate=abc-123&jurisdiction=nsw')
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body)['vehicles'][0]['make'], 'Holden')
        called = urlopen.call_args.args[0]
        self.assertTrue(called.startswith('https://robot.motorweb.com.au/b2b/autodescription/generate/xml/1.1?'))
        self.assertIn('plate=ABC123', called)
        self.assertIn('jurisdiction=NSW', called)
        status, _, body = call('/api/motorweb/lookup', 'vin=not-a-vin')
        self.assertEqual(status, '400 Bad Request')
        self.assertIn('17-character VIN', json.loads(body)['error'])

    def test_default_base_url_is_uat(self):
        self.assertEqual(app.motorweb_base_url(), app.DEFAULT_BASE_URL)
        self.assertIn('robot.uat.motorweb.com.au', app.DEFAULT_BASE_URL)
        os.environ['MOTORWEB_UAT_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_UAT_PASSWORD'] = 'pw'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)) as urlopen:
            status, _, _ = call('/api/motorweb/lookup', 'plate=CB03&jurisdiction=QLD')
        self.assertEqual(status, '200 OK')
        self.assertIn('https://robot.uat.motorweb.com.au/', urlopen.call_args.args[0])

    def test_rate_limit_is_per_ip_and_skips_health(self):
        os.environ['LOOKUP_RATE_LIMIT_PER_MINUTE'] = '2'
        os.environ['MOTORWEB_ENABLED'] = 'false'
        first, _, _ = call('/api/motorweb/lookup', extra={'REMOTE_ADDR': '203.0.113.8'})
        second, _, _ = call('/api/motorweb/lookup', extra={'REMOTE_ADDR': '203.0.113.8'})
        third, headers, body = call('/api/motorweb/lookup', extra={'REMOTE_ADDR': '203.0.113.8'})
        other, _, other_body = call('/api/motorweb/lookup', extra={'REMOTE_ADDR': '203.0.113.9'})
        health, _, health_body = call('/health', extra={'REMOTE_ADDR': '203.0.113.8'})
        self.assertEqual(first, '503 Service Unavailable')
        self.assertEqual(second, '503 Service Unavailable')
        self.assertEqual(third, '429 Too Many Requests')
        self.assertEqual(headers['Retry-After'], '60')
        self.assertEqual(json.loads(body)['error'], 'Too many lookups. Try again in a minute.')
        self.assertEqual(other, '503 Service Unavailable')
        self.assertEqual(json.loads(other_body)['error'], 'lookup not yet enabled')
        self.assertEqual(health, '200 OK')
        self.assertEqual(json.loads(health_body)['motorweb'], 'inactive')

    def test_rate_limit_trusts_do_connecting_ip(self):
        os.environ['LOOKUP_RATE_LIMIT_PER_MINUTE'] = '1'
        os.environ['MOTORWEB_ENABLED'] = 'false'
        shared = {
            'HTTP_X_FORWARDED_FOR': '10.0.0.8',
            'HTTP_DO_CONNECTING_IP': '198.51.100.20',
        }
        self.assertEqual(call('/api/motorweb/lookup', extra=shared)[0], '503 Service Unavailable')
        self.assertEqual(call('/api/motorweb/lookup', extra=shared)[0], '429 Too Many Requests')
        other = dict(shared, HTTP_DO_CONNECTING_IP='198.51.100.21')
        self.assertEqual(call('/api/motorweb/lookup', extra=other)[0], '503 Service Unavailable')

    def test_cors_keeps_shopthebuild_and_existing_origins(self):
        for origin in sorted(app.ALLOWED_ORIGINS):
            _, headers, _ = call('/health', origin=origin)
            self.assertEqual(headers['Access-Control-Allow-Origin'], origin)
            self.assertEqual(headers['Vary'], 'Origin')
        _, headers, _ = call('/health', origin='https://evil.example')
        self.assertEqual(app.DEFAULT_ORIGIN, 'https://www.shopthebuild.com.au')
        self.assertEqual(headers['Access-Control-Allow-Origin'], app.DEFAULT_ORIGIN)
        self.assertIn('https://shopthebuild.com.au', app.ALLOWED_ORIGINS)
        self.assertIn('https://www.shopthebuild.com.au', app.ALLOWED_ORIGINS)

    def test_upstream_errors_do_not_leak_and_are_not_the_disabled_message(self):
        os.environ['MOTORWEB_P12_BASE64'] = '@@@not-base64'
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        status, _, body = call('/api/motorweb/lookup', 'plate=CB03&jurisdiction=QLD')
        self.assertEqual(status, '503 Service Unavailable')
        self.assertEqual(json.loads(body), {'error': 'The MotorWeb test connection is unavailable.'})
        self.assertNotIn('@@@not-base64', body.decode())
        self.assertNotIn('pw', body.decode())

        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', side_effect=urllib.error.HTTPError(
                    'https://robot.uat.motorweb.com.au/', 400, 'Bad Request', None, io.BytesIO(b''))):
            status, _, body = call('/api/motorweb/lookup', 'vin=6G1FF4EP0FL101726')
        self.assertEqual(status, '404 Not Found')
        self.assertEqual(json.loads(body)['error'], 'MotorWeb could not match that test vehicle.')

        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', side_effect=urllib.error.HTTPError(
                    'https://robot.uat.motorweb.com.au/', 502, 'Bad Gateway', None, io.BytesIO(b''))):
            status, _, body = call('/api/motorweb/lookup', 'vin=6G1FF4EP0FL101726')
        self.assertEqual(status, '502 Bad Gateway')
        self.assertEqual(json.loads(body)['error'], 'MotorWeb could not complete the test lookup.')

    def test_bad_upstream_payload_is_unavailable(self):
        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(b'<nope/>')):
            status, _, body = call('/api/motorweb/lookup', 'plate=CB03&jurisdiction=QLD')
        self.assertEqual(status, '503 Service Unavailable')
        self.assertEqual(json.loads(body)['error'], 'The MotorWeb test connection is unavailable.')
        app.lookup.cache_clear()
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(b'x' * 262145)):
            status, _, _ = call('/api/motorweb/lookup', 'plate=ZR22&jurisdiction=VIC')
        self.assertEqual(status, '503 Service Unavailable')

    def test_unknown_path_and_method(self):
        self.assertEqual(call('/nope')[0], '404 Not Found')
        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        self.assertEqual(call('/api/motorweb/lookup', method='POST')[0], '405 Method Not Allowed')
        os.environ['MOTORWEB_ENABLED'] = '0'
        self.assertEqual(call('/api/motorweb/lookup', method='POST')[0], '503 Service Unavailable')

    def test_threaded_rate_limit_does_not_exceed_cap(self):
        os.environ['LOOKUP_RATE_LIMIT_PER_MINUTE'] = '20'
        os.environ['MOTORWEB_ENABLED'] = 'false'
        statuses = []
        lock = threading.Lock()

        def hit():
            status, _, _ = call('/api/motorweb/lookup', extra={'REMOTE_ADDR': '192.0.2.40'})
            with lock:
                statuses.append(status)

        threads = [threading.Thread(target=hit) for _ in range(40)]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        self.assertEqual(sum(status.startswith('503') for status in statuses), 20)
        self.assertEqual(sum(status.startswith('429') for status in statuses), 20)

    def test_flag_parsing(self):
        self.assertTrue(app.env_flag('MOTORWEB_ENABLED', True))
        os.environ['MOTORWEB_ENABLED'] = 'FALSE'
        self.assertFalse(app.env_flag('MOTORWEB_ENABLED', True))
        os.environ['PLATE_ALLOWLIST_ENABLED'] = 'on'
        self.assertTrue(app.plate_allowlist_enabled())
        os.environ['LOOKUP_RATE_LIMIT_PER_MINUTE'] = 'nope'
        self.assertEqual(app.lookup_rate_limit(), 30)


class StripeResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload).encode()

    def read(self, _n=-1):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def post_raw(path, raw, origin='https://www.shopthebuild.online', signature=''):
    extra = {
        'wsgi.input': io.BytesIO(raw),
        'CONTENT_LENGTH': str(len(raw)),
        'HTTP_ORIGIN': origin,
    }
    if signature:
        extra['HTTP_STRIPE_SIGNATURE'] = signature
    return call(path, method='POST', origin=origin, extra=extra)


class PaywallTests(unittest.TestCase):
    setUp = AppTests.setUp
    tearDown = AppTests.tearDown
    def enable_lookup(self):
        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        os.environ['PLATE_ALLOWLIST_ENABLED'] = 'false'
        os.environ['PAYWALL_ENABLED'] = 'true'

    def test_paywall_off_does_not_add_report_id_or_daily_cap(self):
        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        os.environ['PLATE_ALLOWLIST_ENABLED'] = 'false'
        os.environ['FREE_LOOKUP_DAILY_LIMIT'] = '1'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)):
            first, _, body = call('/api/motorweb/lookup', 'plate=ABC123&jurisdiction=NSW')
            second, _, _ = call('/api/motorweb/lookup', 'plate=ABC123&jurisdiction=NSW')
        self.assertEqual(first, '200 OK')
        self.assertEqual(second, '200 OK')
        payload = json.loads(body)
        self.assertNotIn('reportId', payload)
        status, _, disabled = call('/api/create-checkout-session', method='POST')
        self.assertEqual(status, '404 Not Found')
        self.assertEqual(json.loads(disabled)['error'], 'paywall disabled')

    def test_free_lookup_daily_limit_counts_motorweb_calls(self):
        self.enable_lookup()
        os.environ['FREE_LOOKUP_DAILY_LIMIT'] = '2'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)) as urlopen:
            first, _, body = call('/api/motorweb/lookup', 'plate=ABC123&jurisdiction=NSW', extra={'REMOTE_ADDR': '198.51.100.8'})
            second, _, _ = call('/api/motorweb/lookup', 'plate=ABC124&jurisdiction=NSW', extra={'REMOTE_ADDR': '198.51.100.8'})
            third, _, limited = call('/api/motorweb/lookup', 'plate=ABC125&jurisdiction=NSW', extra={'REMOTE_ADDR': '198.51.100.8'})
            other, _, _ = call('/api/motorweb/lookup', 'plate=ABC126&jurisdiction=NSW', extra={'REMOTE_ADDR': '198.51.100.9'})
        self.assertEqual(first, '200 OK')
        self.assertTrue(json.loads(body)['reportId'])
        self.assertEqual(second, '200 OK')
        self.assertEqual(third, '429 Too Many Requests')
        self.assertEqual(json.loads(limited)['error'], 'Free lookup limit reached for today.')
        self.assertEqual(other, '200 OK')
        self.assertEqual(urlopen.call_count, 3)
        self.assertNotIn('ABC123', json.dumps(app._REPORTS))

    def test_checkout_uses_stripe_test_api_and_unlock_follows_webhook(self):
        self.enable_lookup()
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        self.assertEqual(app.stripe_price_aud(), 500)
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)):
            _, _, body = call('/api/motorweb/lookup', 'vin=6G1FF4EP0FL101726')
        report_id = json.loads(body)['reportId']
        status, _, locked = call('/api/report-unlock', f'reportId={report_id}')
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(locked)['unlocked'])
        stripe_body = {'id': 'cs_test_123', 'url': 'https://checkout.stripe.com/c/pay/cs_test_123'}
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(stripe_body)) as urlopen:
            status, _, checkout = post_raw('/api/create-checkout-session', json.dumps({
                'reportId': report_id,
                'successUrl': 'https://www.shopthebuild.online/?report=' + report_id,
                'cancelUrl': 'https://www.shopthebuild.online/',
            }).encode())
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(checkout)['url'], stripe_body['url'])
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.stripe.com/v1/checkout/sessions')
        posted = request.data.decode()
        self.assertIn('unit_amount%5D=500', posted)
        self.assertIn('currency%5D=aud', posted)
        self.assertIn(f'metadata%5Breport_id%5D={report_id}', posted)
        self.assertIn('session_id%3D%7BCHECKOUT_SESSION_ID%7D', posted)
        self.assertEqual(posted.count('CHECKOUT_SESSION_ID'), 1)
        self.assertNotIn('sk_test_example', posted)
        self.assertEqual(request.get_header('Authorization'), 'Bearer sk_test_example')
        raw = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {'payment_status': 'paid', 'metadata': {'report_id': report_id}}},
        }).encode()
        timestamp = int(time.time())
        signature = hmac.new(b'whsec_test_example', f'{timestamp}.'.encode() + raw, hashlib.sha256).hexdigest()
        bad, _, _ = post_raw('/api/stripe/webhook', raw, signature='t=%d,v1=%s' % (timestamp, '0' * 64))
        self.assertEqual(bad, '400 Bad Request')
        status, _, still_locked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(still_locked)['unlocked'])
        status, _, paid = post_raw('/api/stripe/webhook', raw, signature=f't={timestamp},v1={signature}')
        self.assertEqual(status, '200 OK')
        status, _, unlocked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertEqual(status, '200 OK')
        self.assertTrue(json.loads(unlocked)['unlocked'])

    def _issued_report(self):
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)):
            _, _, body = call('/api/motorweb/lookup', 'vin=6G1FF4EP0FL101726')
        return json.loads(body)['reportId']

    def _sign(self, raw):
        timestamp = int(time.time())
        signature = hmac.new(b'whsec_test_example', f'{timestamp}.'.encode() + raw, hashlib.sha256).hexdigest()
        return f't={timestamp},v1={signature}'

    def _paid_session(self, report_id, session_id='cs_test_persist123', **overrides):
        session = {
            'id': session_id,
            'payment_status': 'paid',
            'status': 'complete',
            'mode': 'payment',
            'currency': 'aud',
            'amount_total': 500,
            'livemode': False,
            'client_reference_id': report_id,
            'metadata': {'report_id': report_id},
        }
        session.update(overrides)
        return session

    def test_restart_rechecks_paid_session_and_accepts_proof(self):
        self.enable_lookup()
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        report_id = self._issued_report()
        session_id = 'cs_test_persist123'
        app.clear_paywall_state()
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(self._paid_session(report_id, session_id))) as urlopen:
            status, _, body = call('/api/report-unlock', f'reportId={report_id}&sessionId={session_id}')
        self.assertEqual(status, '200 OK')
        payload = json.loads(body)
        self.assertTrue(payload['unlocked'])
        self.assertEqual(payload['sessionId'], session_id)
        self.assertEqual(payload['proof'], app.unlock_proof(report_id, session_id))
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.stripe.com/v1/checkout/sessions/' + session_id)
        self.assertEqual(request.get_method(), 'GET')
        self.assertNotIn('sk_test_example', request.full_url)
        proof = payload['proof']
        app.clear_paywall_state()
        with patch('app.urllib.request.urlopen', side_effect=AssertionError('stripe should not be called')):
            status, _, again = call('/api/report-unlock', f'reportId={report_id}&sessionId={session_id}&proof={proof}')
        self.assertEqual(status, '200 OK')
        self.assertTrue(json.loads(again)['unlocked'])

    def test_unpaid_wrong_amount_and_forged_proof_stay_locked(self):
        self.enable_lookup()
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        report_id = self._issued_report()
        forged = 'ab' * 32
        unpaid = self._paid_session(report_id, 'cs_test_unpaid123', payment_status='unpaid', status='open')
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(unpaid)):
            status, _, body = call('/api/report-unlock', f'reportId={report_id}&sessionId=cs_test_unpaid123&proof={forged}')
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(body)['unlocked'])
        self.assertNotIn('proof', json.loads(body))
        cheap = self._paid_session(report_id, 'cs_test_cheap1234', amount_total=100)
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(cheap)):
            _, _, body = call('/api/report-unlock', f'reportId={report_id}&sessionId=cs_test_cheap1234')
        self.assertFalse(json.loads(body)['unlocked'])
        other = self._paid_session('different-report-id1', 'cs_test_otherrep01')
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(other)):
            _, _, body = call('/api/report-unlock', f'reportId={report_id}&sessionId=cs_test_otherrep01')
        self.assertFalse(json.loads(body)['unlocked'])
        live = self._paid_session(report_id, 'cs_live_notthisone', livemode=True)
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(live)):
            status, _, body = call('/api/report-unlock', 'reportId=%s&sessionId=cs_live_notthisone' % report_id)
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(body)['unlocked'])

    def test_fake_and_unpaid_webhooks_do_not_unlock(self):
        self.enable_lookup()
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        report_id = self._issued_report()
        unpaid = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {
                'id': 'cs_test_unpaid999',
                'payment_status': 'unpaid',
                'metadata': {'report_id': report_id},
            }},
        }).encode()
        with patch('app.urllib.request.urlopen', side_effect=AssertionError('unpaid webhook must not call stripe')):
            status, _, _ = post_raw('/api/stripe/webhook', unpaid, signature=self._sign(unpaid))
        self.assertEqual(status, '200 OK')
        status, _, locked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertFalse(json.loads(locked)['unlocked'])

        fake_id = 'cs_test_fakewebhook'
        fake_report = 'not-a-customer-report'
        fake = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {
                'id': fake_id,
                'payment_status': 'paid',
                'metadata': {'report_id': fake_report},
            }},
        }).encode()
        error = urllib.error.HTTPError(
            'https://api.stripe.com/v1/checkout/sessions/' + fake_id,
            404, 'missing', {}, io.BytesIO(b'{}'),
        )
        with patch('app.urllib.request.urlopen', side_effect=error):
            status, _, _ = post_raw('/api/stripe/webhook', fake, signature=self._sign(fake))
        self.assertEqual(status, '200 OK')
        missing, _, _ = call('/api/report-unlock', 'reportId=' + fake_report)
        self.assertEqual(missing, '404 Not Found')
        status, _, locked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertFalse(json.loads(locked)['unlocked'])

        # A paid-looking event for a real report still stays locked when Stripe has no such payment.
        spoof = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {
                'id': 'cs_test_spoofed01',
                'payment_status': 'paid',
                'metadata': {'report_id': report_id},
            }},
        }).encode()
        denied = self._paid_session(report_id, 'cs_test_spoofed01', payment_status='unpaid', status='open')
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(denied)):
            status, _, _ = post_raw('/api/stripe/webhook', spoof, signature=self._sign(spoof))
        self.assertEqual(status, '200 OK')
        status, _, locked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertFalse(json.loads(locked)['unlocked'])

    def test_webhook_after_restart_keeps_a_confirmed_payment(self):
        self.enable_lookup()
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        report_id = self._issued_report()
        session_id = 'cs_test_afterrestart'
        app.clear_paywall_state()
        raw = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': self._paid_session(report_id, session_id)},
        }).encode()
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(self._paid_session(report_id, session_id))):
            status, _, _ = post_raw('/api/stripe/webhook', raw, signature=self._sign(raw))
        self.assertEqual(status, '200 OK')
        status, _, unlocked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertEqual(status, '200 OK')
        self.assertTrue(json.loads(unlocked)['unlocked'])
        self.assertEqual(json.loads(unlocked)['proof'], app.unlock_proof(report_id, session_id))

    def test_permission_denied_only_trusts_a_session_this_process_issued(self):
        self.enable_lookup()
        os.environ['STRIPE_SECRET_KEY'] = 'rk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        report_id = self._issued_report()
        session_id = 'cs_test_issued1234'
        stripe_body = {'id': session_id, 'url': 'https://checkout.stripe.com/c/pay/' + session_id}
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(stripe_body)):
            status, _, _ = post_raw('/api/create-checkout-session', json.dumps({
                'reportId': report_id,
                'successUrl': 'https://www.shopthebuild.com.au/?report=' + report_id + '&session_id={CHECKOUT_SESSION_ID}',
                'cancelUrl': 'https://www.shopthebuild.com.au/',
            }).encode())
        self.assertEqual(status, '200 OK')
        denied = urllib.error.HTTPError('https://api.stripe.com/', 403, 'denied', {}, io.BytesIO(b'{}'))
        raw = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {'id': session_id, 'payment_status': 'paid', 'metadata': {'report_id': report_id}}},
        }).encode()
        with patch('app.urllib.request.urlopen', side_effect=denied):
            status, _, _ = post_raw('/api/stripe/webhook', raw, signature=self._sign(raw))
        self.assertEqual(status, '200 OK')
        status, _, unlocked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertTrue(json.loads(unlocked)['unlocked'])

        other = self._issued_report()
        stranger = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {'id': 'cs_test_stranger01', 'payment_status': 'paid', 'metadata': {'report_id': other}}},
        }).encode()
        denied_again = urllib.error.HTTPError('https://api.stripe.com/', 403, 'denied', {}, io.BytesIO(b'{}'))
        with patch('app.urllib.request.urlopen', side_effect=denied_again):
            post_raw('/api/stripe/webhook', stranger, signature=self._sign(stranger))
        status, _, locked = call('/api/report-unlock', 'reportId=' + other)
        self.assertFalse(json.loads(locked)['unlocked'])

    def test_free_lookup_limit_is_unchanged_by_unlock_checks(self):
        self.enable_lookup()
        os.environ['FREE_LOOKUP_DAILY_LIMIT'] = '3'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)):
            for plate in ('AAA111', 'BBB222', 'CCC333'):
                status, _, _ = call('/api/motorweb/lookup', f'plate={plate}&jurisdiction=NSW', extra={'REMOTE_ADDR': '203.0.113.10'})
                self.assertEqual(status, '200 OK')
            status, _, limited = call('/api/motorweb/lookup', 'plate=DDD444&jurisdiction=NSW', extra={'REMOTE_ADDR': '203.0.113.10'})
        self.assertEqual(status, '429 Too Many Requests')
        self.assertEqual(json.loads(limited)['error'], 'Free lookup limit reached for today.')


class MerchTests(unittest.TestCase):
    setUp = AppTests.setUp
    tearDown = AppTests.tearDown

    def _post(self, payload, origin='https://www.shopthebuild.com.au'):
        return post_raw(merch.PATH, json.dumps(payload).encode(), origin=origin)

    def test_merch_is_off_by_default_and_ignores_the_report_paywall(self):
        self.assertFalse(merch.merch_enabled())
        os.environ['PAYWALL_ENABLED'] = 'true'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        with patch('app.urllib.request.urlopen') as urlopen:
            status, _, body = self._post({'items': [{
                'sku': 'hoodie', 'colour': 'black', 'size': 'M', 'quantity': 1,
            }]})
        self.assertEqual(status, '404 Not Found')
        self.assertEqual(json.loads(body)['error'], 'merch disabled')
        urlopen.assert_not_called()

    def test_checkout_uses_inline_prices_size_colour_and_au_shipping_only(self):
        os.environ['MERCH_ENABLED'] = 'true'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        payload = {
            'items': [
                {'sku': 'jumper', 'colour': 'black', 'size': 'XXL', 'quantity': 1},
                {'sku': 'tee', 'colour': 'black', 'size': 'M', 'quantity': 2},
                {'sku': 'cap', 'colour': 'black', 'size': 'adjustable', 'quantity': 1},
                {'sku': 'sticker', 'colour': 'white', 'size': '3x3', 'quantity': 1},
                {'sku': 'mug', 'colour': 'black', 'size': '11oz', 'quantity': 1},
            ],
            'successUrl': 'https://www.shopthebuild.com.au/merch.html?merch=success',
            'cancelUrl': 'https://www.shopthebuild.com.au/merch.html?merch=cancelled',
        }
        stripe_body = {'id': 'cs_test_merch', 'url': 'https://checkout.stripe.com/c/pay/cs_test_merch'}
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(stripe_body)) as urlopen:
            status, _, body = self._post(payload)
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body)['url'], stripe_body['url'])
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.stripe.com/v1/checkout/sessions')
        posted = urllib.parse.unquote_plus(request.data.decode())
        self.assertIn('unit_amount]=6400', posted)
        self.assertIn('unit_amount]=4000', posted)
        self.assertIn('unit_amount]=3000', posted)
        self.assertIn('unit_amount]=700', posted)
        self.assertIn('unit_amount]=2400', posted)
        self.assertIn('currency]=aud', posted)
        self.assertIn('Black, size 2XL', posted)
        self.assertIn('Black, size M', posted)
        self.assertIn('Black, one size', posted)
        self.assertIn('White, 3x3', posted)
        self.assertIn('shipping_address_collection[allowed_countries][0]=AU', posted)
        self.assertIn('phone_number_collection[enabled]=true', posted)
        self.assertNotIn('allowed_countries][1]', posted)
        self.assertNotIn('report_id', posted)
        self.assertIn('metadata[kind]=merch', posted)
        self.assertIn('metadata[printful_items]=5742930029:1|5742930728:2|5742936769:1|5742940247:1|5742943591:1', posted)
        self.assertNotIn('sk_test_example', posted)
        self.assertEqual(merch.HOODIE_CENTS, 6400)
        self.assertEqual(merch.TEE_CENTS, 4000)
        self.assertEqual(merch.CAP_CENTS, 3000)
        self.assertEqual(merch.STICKER_CENTS, 700)
        self.assertEqual(merch.MUG_CENTS, 2400)

    def test_checkout_accepts_frontend_jumper_xxl_and_new_printful_colours(self):
        os.environ['MERCH_ENABLED'] = 'true'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        payload = {
            'items': [
                {'sku': 'jumper', 'colour': 'navy', 'size': 'XXL', 'option': '', 'quantity': 1},
                {'sku': 'tee', 'colour': 'maroon', 'size': 'L', 'option': '', 'quantity': 1},
                {'sku': 'cap', 'colour': 'forest-green', 'size': 'adjustable', 'option': '', 'quantity': 1},
            ],
            'successUrl': 'https://www.shopthebuild.com.au/merch.html?merch=success',
            'cancelUrl': 'https://www.shopthebuild.com.au/merch.html?merch=cancelled',
        }
        stripe_body = {'id': 'cs_test_colours', 'url': 'https://checkout.stripe.com/c/pay/cs_test_colours'}
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(stripe_body)) as urlopen:
            status, _, body = self._post(payload)
        self.assertEqual(status, '200 OK')
        posted = urllib.parse.unquote_plus(urlopen.call_args.args[0].data.decode())
        self.assertIn('Navy, size 2XL', posted)
        self.assertIn('Maroon, size L', posted)
        self.assertIn('Forest Green, one size', posted)
        self.assertIn('metadata[printful_items]=5744817176:1|5744820956:1|5744821526:1', posted)
        self.assertIn('unit_amount]=6400', posted)
        self.assertIn('unit_amount]=4000', posted)
        self.assertIn('unit_amount]=3000', posted)

    def test_size_and_colour_are_required_and_graphite_is_not_a_colour(self):
        os.environ['MERCH_ENABLED'] = 'true'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        missing, _, body = self._post({'items': [{'sku': 'tee', 'colour': 'black'}],
            'successUrl': 'https://www.shopthebuild.com.au/merch.html',
            'cancelUrl': 'https://www.shopthebuild.com.au/merch.html'})
        self.assertEqual(missing, '400 Bad Request')
        self.assertEqual(json.loads(body)['error'], 'Choose a size.')
        graphite, _, body = self._post({'items': [{'sku': 'hoodie', 'colour': 'graphite', 'size': 'M'}],
            'successUrl': 'https://www.shopthebuild.com.au/merch.html',
            'cancelUrl': 'https://www.shopthebuild.com.au/merch.html'})
        self.assertEqual(graphite, '400 Bad Request')
        self.assertEqual(json.loads(body)['error'], 'That colour is not available.')
        stripe_body = {'id': 'cs_test_cap', 'url': 'https://checkout.stripe.com/c/pay/cs_test_cap'}
        with patch('app.urllib.request.urlopen', return_value=StripeResponse(stripe_body)) as urlopen:
            cap, _, body = self._post({
                'items': [{'sku': 'cap', 'colour': 'black'}],
                'successUrl': 'https://www.shopthebuild.com.au/merch.html',
                'cancelUrl': 'https://www.shopthebuild.com.au/merch.html',
            })
        self.assertEqual(cap, '200 OK')
        posted = urllib.parse.unquote_plus(urlopen.call_args.args[0].data.decode())
        self.assertIn('Black, one size', posted)
        self.assertIn('unit_amount]=3000', posted)

    def test_merch_payment_does_not_unlock_a_report(self):
        os.environ['PAYWALL_ENABLED'] = 'true'
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        os.environ['PRINTFUL_API_TOKEN'] = 'printful_test_token'
        os.environ['MOTORWEB_P12_BASE64'] = 'YQ=='
        os.environ['MOTORWEB_P12_PASSWORD'] = 'pw'
        os.environ['PLATE_ALLOWLIST_ENABLED'] = 'false'
        with patch('app.client_context', return_value=ssl.create_default_context()), \
                patch('app.urllib.request.urlopen', return_value=FakeResponse(SAMPLE_XML)):
            _, _, body = call('/api/motorweb/lookup', 'vin=6G1FF4EP0FL101726')
        report_id = json.loads(body)['reportId']
        raw = json.dumps({
            'type': 'checkout.session.completed',
            'data': {'object': {
                'id': 'cs_test_merchpay',
                'payment_status': 'paid',
                'metadata': {
                    'kind': 'merch',
                    'report_id': report_id,
                    'printful_items': '5742930026:1',
                },
                'client_reference_id': report_id,
                'customer_details': {'name': 'Alex Buyer', 'email': 'alex@example.com', 'phone': '0400000000'},
                'shipping_details': {
                    'name': 'Alex Buyer',
                    'address': {
                        'line1': '1 Test Street',
                        'city': 'Melbourne',
                        'state': 'VIC',
                        'postal_code': '3000',
                        'country': 'AU',
                    },
                },
            }},
        }).encode()
        timestamp = int(time.time())
        signature = hmac.new(b'whsec_test_example', f'{timestamp}.'.encode() + raw, hashlib.sha256).hexdigest()
        with patch('app.urllib.request.urlopen', return_value=StripeResponse({'code': 200, 'result': {'id': 1}})):
            status, _, _ = post_raw('/api/stripe/webhook', raw, signature=f't={timestamp},v1={signature}')
        self.assertEqual(status, '200 OK')
        status, _, locked = call('/api/report-unlock', 'reportId=' + report_id)
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(locked)['unlocked'])


if __name__ == '__main__':
    unittest.main()
