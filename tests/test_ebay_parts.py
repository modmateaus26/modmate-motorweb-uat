"""eBay Australia vehicle parts search. No live eBay calls."""
import io
import json
import os
import time
import unittest
import urllib.error
import urllib.parse
from unittest.mock import patch

import app
import ebay_parts

TRACKED = (
    'EBAY_CLIENT_ID',
    'EBAY_CLIENT_SECRET',
    'EBAY_CAMPAIGN_ID',
    'EBAY_ENV',
    'EBAY_PARTS_ENABLED',
    'EBAY_PARTS_RATE_LIMIT_PER_MINUTE',
)
TOKEN_BODY = {
    'access_token': 'tok_test_application',
    'expires_in': 7200,
    'token_type': 'Application Access Token',
}
SEARCH_BODY = {
    'itemSummaries': [
        {
            'title': 'Front brake pads for Holden Commodore',
            'price': {'value': '89.95', 'currency': 'AUD'},
            'image': {'imageUrl': 'https://i.ebayimg.com/images/g/example/s-l500.jpg'},
            'condition': 'New',
            'compatibilityMatch': 'EXACT',
            'compatibilityProperties': [
                {'name': 'Year', 'value': '2015'},
                {'name': 'Make', 'value': 'Holden'},
                {'name': 'Model', 'value': 'Commodore'},
            ],
            'itemAffiliateWebUrl': 'https://www.ebay.com.au/itm/123?mkevt=1&mkcid=1&mkrid=705-53470-19255-0&campid=1234567890',
            'itemWebUrl': 'https://www.ebay.com.au/itm/123',
        },
        {
            'title': 'Possible fitment rotor',
            'price': {'value': '120.00', 'currency': 'AUD'},
            'image': {'imageUrl': 'https://i.ebayimg.com/images/g/rotor/s-l500.jpg'},
            'condition': 'New',
            'compatibilityMatch': 'POSSIBLE',
            'itemAffiliateWebUrl': 'https://www.ebay.com.au/itm/456?campid=1234567890',
        },
        {
            'title': 'Unrelated listing without fitment',
            'price': {'value': '10.00', 'currency': 'AUD'},
            'itemWebUrl': 'https://www.ebay.com.au/itm/789',
        },
    ]
}


class FakeResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload).encode()

    def read(self, _n=None):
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


def enable_ebay():
    os.environ['EBAY_PARTS_ENABLED'] = 'true'
    os.environ['EBAY_CLIENT_ID'] = 'ShannonApp-ShopTheBuild-PRD-example'
    os.environ['EBAY_CLIENT_SECRET'] = 'PRD-secret-value-do-not-log'
    os.environ['EBAY_CAMPAIGN_ID'] = '1234567890'
    os.environ['EBAY_ENV'] = 'production'


class EbayPartsTests(unittest.TestCase):
    def setUp(self):
        self._saved = {key: os.environ.get(key) for key in TRACKED}
        for key in TRACKED:
            os.environ.pop(key, None)
        ebay_parts.clear_state()
        app.clear_rate_limits()

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        ebay_parts.clear_state()
        app.clear_rate_limits()

    def test_missing_vars_return_disabled_without_calling_ebay(self):
        with patch('ebay_parts.urllib.request.urlopen') as urlopen:
            status, headers, body = call(
                '/api/vehicle-parts',
                'make=Holden&model=Commodore&year=2015&category=brakes',
                origin='https://www.shopthebuild.com.au',
            )
        self.assertEqual(status, '200 OK')
        self.assertEqual(headers['Access-Control-Allow-Origin'], 'https://www.shopthebuild.com.au')
        self.assertEqual(json.loads(body), {'enabled': False, 'marketplace': 'EBAY_AU', 'parts': []})
        urlopen.assert_not_called()

    def test_flag_must_be_true_even_when_keys_exist(self):
        enable_ebay()
        os.environ['EBAY_PARTS_ENABLED'] = 'false'
        with patch('ebay_parts.urllib.request.urlopen') as urlopen:
            status, _, body = call('/api/vehicle-parts', 'make=Holden&model=Commodore&year=2015')
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(body)['enabled'])
        urlopen.assert_not_called()

    def test_enabled_probe_without_vehicle_asks_for_the_car(self):
        enable_ebay()
        status, _, body = call('/api/vehicle-parts')
        payload = json.loads(body)
        self.assertEqual(status, '200 OK')
        self.assertTrue(payload['enabled'])
        self.assertTrue(payload['needsVehicle'])
        self.assertEqual(payload['parts'], [])

    def test_enabled_without_vehicle_is_a_clean_400(self):
        enable_ebay()
        status, _, body = call('/api/vehicle-parts', 'category=brakes')
        payload = json.loads(body)
        self.assertEqual(status, '400 Bad Request')
        self.assertTrue(payload['enabled'])
        self.assertEqual(payload['parts'], [])
        self.assertIn('make, model and year', payload['error'])

    def test_search_uses_browse_api_headers_and_returns_slim_json(self):
        enable_ebay()
        calls = []

        def fake_urlopen(request, timeout=0):
            calls.append(request)
            url = request.full_url
            if url.endswith('/identity/v1/oauth2/token'):
                self.assertEqual(request.get_method(), 'POST')
                self.assertIn('Basic ', request.headers.get('Authorization', ''))
                posted = request.data.decode()
                self.assertIn('grant_type=client_credentials', posted)
                self.assertIn('scope=https%3A%2F%2Fapi.ebay.com%2Foauth%2Fapi_scope', posted)
                return FakeResponse(TOKEN_BODY)
            parsed = urllib.parse.urlparse(url)
            query = urllib.parse.parse_qs(parsed.query)
            self.assertEqual(parsed.path, '/buy/browse/v1/item_summary/search')
            self.assertEqual(query['q'], ['brakes'])
            self.assertEqual(query['category_ids'], ['33559'])
            self.assertEqual(
                query['compatibility_filter'],
                ['Year:2015;Make:Holden;Model:Commodore;Trim:SS;Engine:6.0L V8'],
            )
            headers = {key.lower(): value for key, value in request.headers.items()}
            self.assertEqual(headers.get('x-ebay-c-marketplace-id'), 'EBAY_AU')
            self.assertEqual(headers.get('x-ebay-c-enduserctx'), 'affiliateCampaignId=1234567890')
            self.assertEqual(headers.get('authorization'), 'Bearer tok_test_application')
            return FakeResponse(SEARCH_BODY)

        with patch('ebay_parts.urllib.request.urlopen', side_effect=fake_urlopen):
            status, _, body = call(
                '/api/vehicle-parts',
                'make=Holden&model=Commodore&year=2015&category=brakes&trim=SS&engine=6.0L%20V8',
            )
        payload = json.loads(body)
        text = body.decode()
        self.assertEqual(status, '200 OK')
        self.assertTrue(payload['enabled'])
        self.assertEqual(payload['marketplace'], 'EBAY_AU')
        self.assertEqual(len(payload['parts']), 2)
        first = payload['parts'][0]
        self.assertEqual(first['title'], 'Front brake pads for Holden Commodore')
        self.assertEqual(first['price'], '89.95')
        self.assertEqual(first['currency'], 'AUD')
        self.assertEqual(first['condition'], 'New')
        self.assertEqual(first['compatibilityMatch'], 'EXACT')
        self.assertIn('campid=1234567890', first['url'])
        self.assertEqual(payload['parts'][1]['compatibilityMatch'], 'POSSIBLE')
        self.assertNotIn('PRD-secret-value-do-not-log', text)
        self.assertNotIn('tok_test_application', text)
        self.assertNotIn('ShannonApp-ShopTheBuild-PRD-example', text)
        self.assertEqual(len(calls), 2)

    def test_token_and_search_are_cached(self):
        enable_ebay()
        token_calls = {'n': 0}
        search_calls = {'n': 0}

        def fake_urlopen(request, timeout=0):
            if request.full_url.endswith('/identity/v1/oauth2/token'):
                token_calls['n'] += 1
                return FakeResponse(TOKEN_BODY)
            search_calls['n'] += 1
            return FakeResponse(SEARCH_BODY)

        query = 'make=Toyota&model=Hilux&year=2018&category=filters'
        with patch('ebay_parts.urllib.request.urlopen', side_effect=fake_urlopen):
            first = call('/api/vehicle-parts', query)
            second = call('/api/vehicle-parts', query)
        self.assertEqual(first[0], '200 OK')
        self.assertEqual(json.loads(first[2]), json.loads(second[2]))
        self.assertEqual(token_calls['n'], 1)
        self.assertEqual(search_calls['n'], 1)
        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(
            ebay_parts.search_url(ebay_parts.parse_query({
                'make': ['Toyota'], 'model': ['Hilux'], 'year': ['2018'], 'category': ['filters']
            })[0])
        ).query)
        self.assertEqual(parsed['category_ids'], ['33659'])
        self.assertEqual(parsed['q'], ['filter'])

    def test_sandbox_uses_sandbox_hosts(self):
        enable_ebay()
        os.environ['EBAY_ENV'] = 'sandbox'
        seen = []

        def fake_urlopen(request, timeout=0):
            seen.append(request.full_url)
            if '/identity/v1/oauth2/token' in request.full_url:
                return FakeResponse(TOKEN_BODY)
            return FakeResponse({'itemSummaries': []})

        with patch('ebay_parts.urllib.request.urlopen', side_effect=fake_urlopen):
            status, _, body = call('/api/vehicle-parts', 'make=Mazda&model=MX-5&year=2016&category=exhaust')
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body)['parts'], [])
        self.assertTrue(seen[0].startswith('https://api.sandbox.ebay.com/identity/v1/oauth2/token'))
        self.assertTrue(seen[1].startswith('https://api.sandbox.ebay.com/buy/browse/v1/item_summary/search?'))
        self.assertIn('category_ids=33605', seen[1])

    def test_rate_limit(self):
        enable_ebay()
        os.environ['EBAY_PARTS_RATE_LIMIT_PER_MINUTE'] = '2'

        def fake_urlopen(request, timeout=0):
            if request.full_url.endswith('/identity/v1/oauth2/token'):
                return FakeResponse(TOKEN_BODY)
            return FakeResponse({'itemSummaries': []})

        with patch('ebay_parts.urllib.request.urlopen', side_effect=fake_urlopen):
            self.assertEqual(call('/api/vehicle-parts', 'make=Ford&model=Falcon&year=2012&category=intake')[0], '200 OK')
            self.assertEqual(call('/api/vehicle-parts', 'make=Ford&model=Falcon&year=2013&category=intake')[0], '200 OK')
            status, headers, body = call('/api/vehicle-parts', 'make=Ford&model=Falcon&year=2014&category=intake')
        self.assertEqual(status, '429 Too Many Requests')
        self.assertEqual(headers['Retry-After'], '60')
        self.assertIn('Too many parts searches', json.loads(body)['error'])

    def test_ebay_http_error_does_not_crash_or_leak_secrets(self):
        enable_ebay()

        def fake_urlopen(request, timeout=0):
            if request.full_url.endswith('/identity/v1/oauth2/token'):
                return FakeResponse(TOKEN_BODY)
            raise urllib.error.HTTPError(
                request.full_url, 500, 'upstream', hdrs=None, fp=io.BytesIO(b'{"error":"fail"}')
            )

        with patch('ebay_parts.urllib.request.urlopen', side_effect=fake_urlopen):
            status, _, body = call('/api/vehicle-parts', 'make=Subaru&model=WRX&year=2017&category=cooling')
        text = body.decode()
        self.assertEqual(status, '502 Bad Gateway')
        self.assertEqual(json.loads(body)['parts'], [])
        self.assertNotIn('PRD-secret-value-do-not-log', text)
        self.assertNotIn('tok_test_application', text)

    def test_expired_token_is_refreshed(self):
        enable_ebay()
        ebay_parts._TOKEN['value'] = 'stale'
        ebay_parts._TOKEN['expires_at'] = time.time() - 5
        ebay_parts._TOKEN['env'] = 'production'
        tokens = []

        def fake_urlopen(request, timeout=0):
            if request.full_url.endswith('/identity/v1/oauth2/token'):
                tokens.append('mint')
                return FakeResponse(TOKEN_BODY)
            self.assertEqual(request.headers.get('Authorization'), 'Bearer tok_test_application')
            return FakeResponse({'itemSummaries': []})

        with patch('ebay_parts.urllib.request.urlopen', side_effect=fake_urlopen):
            status, _, _ = call('/api/vehicle-parts', 'make=Honda&model=Civic&year=2018&category=lighting')
        self.assertEqual(status, '200 OK')
        self.assertEqual(tokens, ['mint'])

    def test_options_and_method_guard(self):
        status, headers, _ = call('/api/vehicle-parts', method='OPTIONS')
        self.assertEqual(status, '204 No Content')
        self.assertIn('GET', headers['Access-Control-Allow-Methods'])
        status, _, _ = call('/api/vehicle-parts', method='POST')
        self.assertEqual(status, '405 Method Not Allowed')

    def test_invalid_campaign_id_keeps_endpoint_disabled(self):
        enable_ebay()
        os.environ['EBAY_CAMPAIGN_ID'] = 'not-a-campaign'
        with patch('ebay_parts.urllib.request.urlopen') as urlopen:
            status, _, body = call('/api/vehicle-parts', 'make=Holden&model=Commodore&year=2015')
        self.assertEqual(status, '200 OK')
        self.assertFalse(json.loads(body)['enabled'])
        urlopen.assert_not_called()


if __name__ == '__main__':
    unittest.main()
