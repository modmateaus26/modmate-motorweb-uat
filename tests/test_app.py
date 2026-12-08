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
from unittest.mock import patch

import app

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

    def read(self):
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


if __name__ == '__main__':
    unittest.main()
