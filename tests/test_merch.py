"""ShopTheBuild merch checkout and Printful fulfilment tests. No live API calls."""
import hashlib
import hmac
import io
import json
import os
import time
import unittest
import urllib.error
import urllib.parse
from unittest.mock import patch

import app
import merch

TRACKED = (
    'MERCH_ENABLED',
    'STRIPE_SECRET_KEY',
    'STRIPE_WEBHOOK_SECRET',
    'PRINTFUL_API_TOKEN',
    'PAYWALL_ENABLED',
)
RETURN_URLS = {
    'successUrl': 'https://www.shopthebuild.com.au/merch.html?merch=success',
    'cancelUrl': 'https://www.shopthebuild.com.au/merch.html?merch=cancelled',
}
CATALOG = (
    ('hoodie', 'black', 'S', 6400, 5742930025),
    ('hoodie', 'black', 'M', 6400, 5742930026),
    ('hoodie', 'black', 'L', 6400, 5742930027),
    ('hoodie', 'black', 'XL', 6400, 5742930028),
    ('hoodie', 'black', '2XL', 6400, 5742930029),
    ('hoodie', 'navy', 'S', 6400, 5744816824),
    ('hoodie', 'navy', 'M', 6400, 5744816932),
    ('hoodie', 'navy', 'L', 6400, 5744817048),
    ('hoodie', 'navy', 'XL', 6400, 5744817151),
    ('hoodie', 'navy', '2XL', 6400, 5744817176),
    ('hoodie', 'forest-green', 'S', 6400, 5744817316),
    ('hoodie', 'forest-green', 'M', 6400, 5744817440),
    ('hoodie', 'forest-green', 'L', 6400, 5744817536),
    ('hoodie', 'forest-green', 'XL', 6400, 5744817552),
    ('hoodie', 'forest-green', '2XL', 6400, 5744817567),
    ('hoodie', 'maroon', 'S', 6400, 5744818903),
    ('hoodie', 'maroon', 'M', 6400, 5744819005),
    ('hoodie', 'maroon', 'L', 6400, 5744819077),
    ('hoodie', 'maroon', 'XL', 6400, 5744819104),
    ('hoodie', 'maroon', '2XL', 6400, 5744819152),
    ('hoodie', 'white', 'S', 6400, 5744824228),
    ('hoodie', 'white', 'M', 6400, 5744824395),
    ('hoodie', 'white', 'L', 6400, 5744824438),
    ('hoodie', 'white', 'XL', 6400, 5744824573),
    ('hoodie', 'white', '2XL', 6400, 5744824606),
    ('hoodie', 'light-blue', 'S', 6400, 5744824712),
    ('hoodie', 'light-blue', 'M', 6400, 5744824794),
    ('hoodie', 'light-blue', 'L', 6400, 5744824956),
    ('hoodie', 'light-blue', 'XL', 6400, 5744825080),
    ('hoodie', 'light-blue', '2XL', 6400, 5744825153),
    ('hoodie', 'sport-grey', 'S', 6400, 5744825475),
    ('hoodie', 'sport-grey', 'M', 6400, 5744825548),
    ('hoodie', 'sport-grey', 'L', 6400, 5744825565),
    ('hoodie', 'sport-grey', 'XL', 6400, 5744825654),
    ('hoodie', 'sport-grey', '2XL', 6400, 5744825696),
    ('hoodie', 'sand', 'S', 6400, 5744825790),
    ('hoodie', 'sand', 'M', 6400, 5744825904),
    ('hoodie', 'sand', 'L', 6400, 5744825920),
    ('hoodie', 'sand', 'XL', 6400, 5744826102),
    ('hoodie', 'sand', '2XL', 6400, 5744826526),
    ('tee', 'black', 'S', 4000, 5742930727),
    ('tee', 'black', 'M', 4000, 5742930728),
    ('tee', 'black', 'L', 4000, 5742930729),
    ('tee', 'black', 'XL', 4000, 5742930730),
    ('tee', 'black', '2XL', 4000, 5742930731),
    ('tee', 'navy', 'S', 4000, 5744819291),
    ('tee', 'navy', 'M', 4000, 5744819575),
    ('tee', 'navy', 'L', 4000, 5744819958),
    ('tee', 'navy', 'XL', 4000, 5744820104),
    ('tee', 'navy', '2XL', 4000, 5744820232),
    ('tee', 'forest-green', 'S', 4000, 5744820427),
    ('tee', 'forest-green', 'M', 4000, 5744820471),
    ('tee', 'forest-green', 'L', 4000, 5744820496),
    ('tee', 'forest-green', 'XL', 4000, 5744820562),
    ('tee', 'forest-green', '2XL', 4000, 5744820656),
    ('tee', 'maroon', 'S', 4000, 5744820788),
    ('tee', 'maroon', 'M', 4000, 5744820857),
    ('tee', 'maroon', 'L', 4000, 5744820956),
    ('tee', 'maroon', 'XL', 4000, 5744821214),
    ('tee', 'maroon', '2XL', 4000, 5744821235),
    ('tee', 'white', 'S', 4000, 5744826548),
    ('tee', 'white', 'M', 4000, 5744826663),
    ('tee', 'white', 'L', 4000, 5744826893),
    ('tee', 'white', 'XL', 4000, 5744826923),
    ('tee', 'white', '2XL', 4000, 5744826956),
    ('tee', 'light-blue', 'S', 4000, 5744827034),
    ('tee', 'light-blue', 'M', 4000, 5744827104),
    ('tee', 'light-blue', 'L', 4000, 5744827167),
    ('tee', 'light-blue', 'XL', 4000, 5744827372),
    ('tee', 'light-blue', '2XL', 4000, 5744827507),
    ('tee', 'sport-grey', 'S', 4000, 5744827642),
    ('tee', 'sport-grey', 'M', 4000, 5744827811),
    ('tee', 'sport-grey', 'L', 4000, 5744827918),
    ('tee', 'sport-grey', 'XL', 4000, 5744827990),
    ('tee', 'sport-grey', '2XL', 4000, 5744828162),
    ('tee', 'sand', 'S', 4000, 5744828211),
    ('tee', 'sand', 'M', 4000, 5744828258),
    ('tee', 'sand', 'L', 4000, 5744828486),
    ('tee', 'sand', 'XL', 4000, 5744828737),
    ('tee', 'sand', '2XL', 4000, 5744828766),
    ('tee', 'lime', 'S', 4000, 5744832088),
    ('tee', 'lime', 'M', 4000, 5744832299),
    ('tee', 'lime', 'L', 4000, 5744832447),
    ('tee', 'lime', 'XL', 4000, 5744832574),
    ('tee', 'lime', '2XL', 4000, 5744832679),
    ('cap', 'black', 'one-size', 3000, 5742936769),
    ('cap', 'navy', 'one-size', 3000, 5744821479),
    ('cap', 'spruce', 'one-size', 3000, 5744821526),
    ('cap', 'white', 'one-size', 3000, 5744828828),
    ('cap', 'light-blue', 'one-size', 3000, 5744828947),
    ('cap', 'stone', 'one-size', 3000, 5744828963),
    ('cap', 'dark-grey', 'one-size', 3000, 5744830304),
    ('cap', 'cranberry', 'one-size', 3000, 5744830476),
    ('sticker', 'white', '3x3', 700, 5742940247),
    ('sticker', 'white', '4x4', 700, 5742940250),
    ('mug', 'black', '11oz', 2400, 5742943591),
    ('mug', 'black', '15oz', 2400, 5742943592),
)


class JsonResponse:
    def __init__(self, payload):
        self._data = json.dumps(payload).encode()

    def read(self, _n=-1):
        return self._data

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False


def call(path, method='GET', extra=None):
    captured = {}

    def start(status, headers):
        captured['status'] = status
        captured['headers'] = headers

    environ = {
        'PATH_INFO': path,
        'REQUEST_METHOD': method,
        'QUERY_STRING': '',
        'REMOTE_ADDR': '127.0.0.1',
        'HTTP_ORIGIN': 'https://www.shopthebuild.com.au',
    }
    if extra:
        environ.update(extra)
    body = b''.join(app.application(environ, start))
    return captured['status'], body


def post_json(path, payload):
    raw = json.dumps(payload).encode()
    return call(path, method='POST', extra={
        'wsgi.input': io.BytesIO(raw),
        'CONTENT_LENGTH': str(len(raw)),
    })


def post_raw(path, raw, signature=''):
    extra = {
        'wsgi.input': io.BytesIO(raw),
        'CONTENT_LENGTH': str(len(raw)),
    }
    if signature:
        extra['HTTP_STRIPE_SIGNATURE'] = signature
    return call(path, method='POST', extra=extra)


def sign(raw, secret=b'whsec_test_example'):
    timestamp = int(time.time())
    signature = hmac.new(secret, f'{timestamp}.'.encode() + raw, hashlib.sha256).hexdigest()
    return f't={timestamp},v1={signature}'


def paid_session(**overrides):
    session = {
        'id': 'cs_test_merchfulfil01',
        'payment_status': 'paid',
        'metadata': {
            'kind': 'merch',
            'printful_items': '5742930026:1|5742940247:2',
            'items': 'hoodie:black:M:1|sticker:white:3x3:2',
        },
        'customer_details': {
            'name': 'Alex Buyer',
            'email': 'alex@example.com',
            'phone': '0400111222',
        },
        'shipping_details': {
            'name': 'Alex Buyer',
            'address': {
                'line1': '10 Example Street',
                'line2': 'Unit 2',
                'city': 'Melbourne',
                'state': 'Victoria',
                'postal_code': '3000',
                'country': 'AU',
            },
        },
    }
    session.update(overrides)
    return session


class MerchCheckoutTests(unittest.TestCase):
    def setUp(self):
        self._saved = {key: os.environ.get(key) for key in TRACKED}
        for key in TRACKED:
            os.environ.pop(key, None)

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _enable(self):
        os.environ['MERCH_ENABLED'] = 'true'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'

    def _checkout(self, items):
        stripe_body = {'id': 'cs_test_merch', 'url': 'https://checkout.stripe.com/c/pay/cs_test_merch'}
        with patch('urllib.request.urlopen', return_value=JsonResponse(stripe_body)) as urlopen:
            status, body = post_json(merch.PATH, {'items': items, **RETURN_URLS})
        posted = ''
        if urlopen.call_args:
            posted = urllib.parse.unquote_plus(urlopen.call_args.args[0].data.decode())
        return status, json.loads(body), posted, urlopen

    def test_merch_disabled_returns_404(self):
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'
        with patch('urllib.request.urlopen') as urlopen:
            status, body = post_json(merch.PATH, {
                'items': [{'sku': 'tee', 'colour': 'black', 'size': 'M', 'quantity': 1}],
                **RETURN_URLS,
            })
        self.assertEqual(status, '404 Not Found')
        self.assertEqual(json.loads(body)['error'], 'merch disabled')
        urlopen.assert_not_called()
        os.environ['MERCH_ENABLED'] = 'false'
        status, body = post_json(merch.PATH, {
            'items': [{'sku': 'tee', 'colour': 'black', 'size': 'M', 'quantity': 1}],
            **RETURN_URLS,
        })
        self.assertEqual(status, '404 Not Found')
        self.assertEqual(json.loads(body)['error'], 'merch disabled')

    def test_checkout_creates_a_session_for_every_printful_variant(self):
        self._enable()
        for sku, colour, size, cents, variant in CATALOG:
            with self.subTest(sku=sku, colour=colour, size=size):
                status, payload, posted, urlopen = self._checkout([
                    {'sku': sku, 'colour': colour, 'size': size, 'quantity': 1},
                ])
                self.assertEqual(status, '200 OK')
                self.assertEqual(payload['url'], 'https://checkout.stripe.com/c/pay/cs_test_merch')
                self.assertEqual(urlopen.call_args.args[0].full_url, 'https://api.stripe.com/v1/checkout/sessions')
                self.assertIn(f'unit_amount]={cents}', posted)
                self.assertIn('currency]=aud', posted)
                self.assertIn(f'metadata[printful_items]={variant}:1', posted)
                self.assertIn('metadata[kind]=merch', posted)
                self.assertIn(f'metadata[items]={sku}:{colour}:{size}:1', posted)
                self.assertIn('shipping_address_collection[allowed_countries][0]=AU', posted)
                self.assertIn('phone_number_collection[enabled]=true', posted)
                self.assertIn('shipping_options[0][shipping_rate_data][fixed_amount][amount]=995', posted)
                self.assertIn('Standard Australian Shipping', posted)
                self.assertNotIn('sk_test_example', posted)

    def test_standard_shipping_below_one_hundred_dollars(self):
        self._enable()
        status, _, posted, _ = self._checkout([
            {'sku': 'hoodie', 'colour': 'black', 'size': 'M', 'quantity': 1},
        ])
        self.assertEqual(status, '200 OK')
        self.assertIn('shipping_options[0][shipping_rate_data][fixed_amount][amount]=995', posted)
        self.assertIn('shipping_options[0][shipping_rate_data][display_name]=Standard Australian Shipping', posted)
        self.assertEqual(merch.shipping_cents(merch.normalise_items([
            {'sku': 'hoodie', 'colour': 'black', 'size': 'M', 'quantity': 1},
        ])), 995)

    def test_free_shipping_at_one_hundred_dollars(self):
        self._enable()
        status, _, posted, _ = self._checkout([
            {'sku': 'hoodie', 'colour': 'black', 'size': 'M', 'quantity': 1},
            {'sku': 'tee', 'colour': 'black', 'size': 'L', 'quantity': 1},
        ])
        self.assertEqual(status, '200 OK')
        self.assertIn('shipping_options[0][shipping_rate_data][fixed_amount][amount]=0', posted)
        self.assertIn('shipping_options[0][shipping_rate_data][display_name]=Free Australian Shipping', posted)
        lines = merch.normalise_items([
            {'sku': 'hoodie', 'colour': 'black', 'size': 'S', 'quantity': 1},
            {'sku': 'tee', 'colour': 'black', 'size': 'S', 'quantity': 1},
        ])
        self.assertEqual(merch.item_subtotal_cents(lines), 10400)
        self.assertEqual(merch.shipping_cents(lines), 0)
        just_under = merch.normalise_items([
            {'sku': 'hoodie', 'colour': 'black', 'size': 'S', 'quantity': 1},
            {'sku': 'cap', 'colour': 'black', 'size': 'one-size', 'quantity': 1},
        ])
        self.assertEqual(merch.item_subtotal_cents(just_under), 9400)
        self.assertEqual(merch.shipping_cents(just_under), 995)
        mug_and_stickers = merch.normalise_items([
            {'sku': 'mug', 'colour': 'black', 'size': '15oz', 'quantity': 3},
            {'sku': 'sticker', 'colour': 'white', 'size': '4x4', 'quantity': 3},
        ])
        self.assertEqual(merch.item_subtotal_cents(mug_and_stickers), 9300)
        self.assertEqual(merch.shipping_cents(mug_and_stickers), 995)

    def test_aliases_keep_canonical_hoodie_and_2xl(self):
        lines = merch.normalise_items([
            {'sku': 'jumper', 'colour': 'black', 'size': 'XXL', 'quantity': 1},
            {'sku': 'tee', 'colour': 'black', 'size': 'XXL', 'quantity': 1},
            {'sku': 'cap', 'colour': 'black', 'size': 'adjustable', 'quantity': 1},
        ])
        self.assertEqual(lines[0]['sku'], 'hoodie')
        self.assertEqual(lines[0]['size'], '2XL')
        self.assertEqual(lines[0]['sync_variant_id'], 5742930029)
        self.assertEqual(lines[1]['size'], '2XL')
        self.assertEqual(lines[1]['sync_variant_id'], 5742930731)
        self.assertEqual(lines[2]['size'], 'one-size')
        self.assertEqual(lines[2]['sync_variant_id'], 5742936769)

    def test_frontend_payload_aliases_and_new_colours(self):
        lines = merch.normalise_items([
            {'sku': 'jumper', 'colour': 'navy', 'size': 'XXL', 'option': '', 'quantity': 1},
            {'sku': 'tee', 'colour': 'Forest Green', 'size': 'M', 'option': '', 'quantity': 1},
            {'sku': 'hats', 'colour': 'forest-green', 'size': 'adjustable', 'option': '', 'quantity': 1},
            {'sku': 'jumper', 'colour': 'baby-blue', 'size': 'M', 'quantity': 1},
            {'sku': 'tee', 'colour': 'grey-marle', 'size': 'L', 'quantity': 1},
            {'sku': 'tee', 'colour': 'volt-lime', 'size': 'XL', 'quantity': 1},
            {'sku': 'sticker-sheet', 'colour': 'white', 'size': '4x4', 'quantity': 1},
        ])
        self.assertEqual(lines[0]['sku'], 'hoodie')
        self.assertEqual(lines[0]['colour'], 'navy')
        self.assertEqual(lines[0]['size'], '2XL')
        self.assertEqual(lines[0]['sync_variant_id'], 5744817176)
        self.assertEqual(lines[0]['detail'], 'Navy, size 2XL')
        self.assertEqual(lines[1]['colour'], 'forest-green')
        self.assertEqual(lines[1]['sync_variant_id'], 5744820471)
        self.assertEqual(lines[1]['detail'], 'Forest Green, size M')
        self.assertEqual(lines[2]['sku'], 'cap')
        self.assertEqual(lines[2]['colour'], 'spruce')
        self.assertEqual(lines[2]['sync_variant_id'], 5744821526)
        self.assertEqual(lines[2]['detail'], 'Spruce, one size')
        self.assertEqual(lines[3]['colour'], 'light-blue')
        self.assertEqual(lines[3]['sync_variant_id'], 5744824794)
        self.assertEqual(lines[4]['colour'], 'sport-grey')
        self.assertEqual(lines[4]['sync_variant_id'], 5744827918)
        self.assertEqual(lines[5]['colour'], 'lime')
        self.assertEqual(lines[5]['sync_variant_id'], 5744832574)
        self.assertEqual(lines[5]['detail'], 'Lime, size XL')
        self.assertEqual(lines[6]['sku'], 'sticker')
        self.assertEqual(lines[6]['sync_variant_id'], 5742940250)

    def test_validation_errors(self):
        self._enable()
        cases = (
            ({'items': []}, 'Choose at least one item.'),
            ({'items': [{'sku': 'poster', 'colour': 'black', 'size': 'M'}]}, 'Unknown item.'),
            ({'items': [{'sku': 'hoodie', 'colour': 'volt-lime', 'size': 'M'}]}, 'That colour is not available.'),
            ({'items': [{'sku': 'hoodie', 'colour': 'lime', 'size': 'M'}]}, 'That colour is not available.'),
            ({'items': [{'sku': 'cap', 'colour': 'maroon', 'size': 'adjustable'}]}, 'That colour is not available.'),
            ({'items': [{'sku': 'cap', 'colour': 'volt-lime', 'size': 'adjustable'}]}, 'That colour is not available.'),
            ({'items': [{'sku': 'cap', 'colour': 'lime', 'size': 'adjustable'}]}, 'That colour is not available.'),
            ({'items': [{'sku': 'tee', 'colour': 'black'}]}, 'Choose a size.'),
            ({'items': [{'sku': 'hoodie', 'colour': 'black', 'size': 'M', 'quantity': 0}]}, 'Quantity is not available.'),
            ({'items': [{'sku': 'hoodie', 'colour': 'black', 'size': 'M', 'quantity': 11}]}, 'Quantity is not available.'),
            ({'items': [{'sku': 'sticker', 'colour': 'white', 'size': '5x5'}]}, 'Choose a size.'),
            ({'items': [{'sku': 'mug', 'colour': 'black', 'size': '11oz'}] * 11}, 'Too many items.'),
        )
        for payload, error in cases:
            with self.subTest(error=error, payload=payload):
                status, body = post_json(merch.PATH, {**payload, **RETURN_URLS})
                self.assertEqual(status, '400 Bad Request')
                self.assertEqual(json.loads(body)['error'], error)


class MerchWebhookTests(unittest.TestCase):
    def setUp(self):
        self._saved = {key: os.environ.get(key) for key in TRACKED}
        for key in TRACKED:
            os.environ.pop(key, None)
        os.environ['STRIPE_WEBHOOK_SECRET'] = 'whsec_test_example'
        os.environ['PRINTFUL_API_TOKEN'] = 'printful_test_token'

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _event(self, event_type, session):
        raw = json.dumps({'type': event_type, 'data': {'object': session}}).encode()
        return raw, sign(raw)

    def test_paid_completed_checkout_posts_printful_order(self):
        session = paid_session()
        raw, signature = self._event('checkout.session.completed', session)
        with patch('urllib.request.urlopen', return_value=JsonResponse({'code': 200, 'result': {'id': 99}})) as urlopen:
            status, body = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body), {'received': True})
        request = urlopen.call_args.args[0]
        self.assertEqual(request.full_url, 'https://api.printful.com/orders?confirm=true')
        self.assertEqual(request.get_header('Authorization'), 'Bearer printful_test_token')
        self.assertEqual(request.get_header('X-pf-store-id'), '19293393')
        payload = json.loads(request.data.decode())
        expected_id = 'stb_' + hashlib.sha256(b'cs_test_merchfulfil01').hexdigest()[:28]
        self.assertEqual(payload['external_id'], expected_id)
        self.assertEqual(len(payload['external_id']), 32)
        self.assertEqual(payload['items'], [
            {'sync_variant_id': 5742930026, 'quantity': 1},
            {'sync_variant_id': 5742940247, 'quantity': 2},
        ])
        self.assertEqual(payload['recipient']['name'], 'Alex Buyer')
        self.assertEqual(payload['recipient']['address1'], '10 Example Street')
        self.assertEqual(payload['recipient']['address2'], 'Unit 2')
        self.assertEqual(payload['recipient']['city'], 'Melbourne')
        self.assertEqual(payload['recipient']['state_code'], 'VIC')
        self.assertEqual(payload['recipient']['country_code'], 'AU')
        self.assertEqual(payload['recipient']['zip'], '3000')
        self.assertEqual(payload['recipient']['email'], 'alex@example.com')
        self.assertEqual(payload['recipient']['phone'], '0400111222')
        self.assertNotIn('printful_test_token', request.data.decode())

    def test_unpaid_completed_checkout_does_not_call_printful(self):
        raw, signature = self._event('checkout.session.completed', paid_session(payment_status='unpaid'))
        with patch('urllib.request.urlopen') as urlopen:
            status, body = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body), {'received': True})
        urlopen.assert_not_called()

    def test_async_payment_succeeded_fulfils_merch(self):
        session = paid_session(
            shipping_details=None,
            collected_information={'shipping_details': {
                'name': 'Alex Buyer',
                'address': {
                    'line1': '2 Queen Street',
                    'city': 'Brisbane',
                    'state': 'Queensland',
                    'postal_code': '4000',
                    'country': 'AU',
                },
            }},
        )
        raw, signature = self._event('checkout.session.async_payment_succeeded', session)
        with patch('urllib.request.urlopen', return_value=JsonResponse({'code': 200})) as urlopen:
            status, _ = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '200 OK')
        payload = json.loads(urlopen.call_args.args[0].data.decode())
        self.assertEqual(payload['recipient']['state_code'], 'QLD')
        self.assertEqual(payload['recipient']['city'], 'Brisbane')
        self.assertEqual(payload['items'][0]['sync_variant_id'], 5742930026)

    def test_australian_state_names_are_normalised(self):
        mapping = {
            'Victoria': 'VIC',
            'New South Wales': 'NSW',
            'Queensland': 'QLD',
            'Western Australia': 'WA',
            'South Australia': 'SA',
            'Tasmania': 'TAS',
            'Australian Capital Territory': 'ACT',
            'Northern Territory': 'NT',
            'NSW': 'NSW',
        }
        for name, code in mapping.items():
            self.assertEqual(merch.au_state_code(name), code)
        session = paid_session()
        session['shipping_details']['address']['state'] = 'New South Wales'
        raw, signature = self._event('checkout.session.completed', session)
        with patch('urllib.request.urlopen', return_value=JsonResponse({'code': 200})) as urlopen:
            status, _ = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '200 OK')
        payload = json.loads(urlopen.call_args.args[0].data.decode())
        self.assertEqual(payload['recipient']['state_code'], 'NSW')

    def test_duplicate_external_id_is_idempotent_success(self):
        raw, signature = self._event('checkout.session.completed', paid_session())
        error = urllib.error.HTTPError(
            'https://api.printful.com/orders?confirm=true',
            400,
            'Bad Request',
            {},
            io.BytesIO(b'{"error":{"message":"External ID already exists"}}'),
        )
        with patch('urllib.request.urlopen', side_effect=error):
            status, body = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '200 OK')
        self.assertEqual(json.loads(body), {'received': True})
        conflict = urllib.error.HTTPError(
            'https://api.printful.com/orders?confirm=true',
            409,
            'Conflict',
            {},
            io.BytesIO(b'{"result":"external_id already used"}'),
        )
        with patch('urllib.request.urlopen', side_effect=conflict):
            status, _ = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '200 OK')

    def test_missing_printful_token_returns_500(self):
        os.environ.pop('PRINTFUL_API_TOKEN', None)
        raw, signature = self._event('checkout.session.completed', paid_session())
        with patch('urllib.request.urlopen') as urlopen:
            status, body = post_raw('/api/stripe/webhook', raw, signature)
        self.assertEqual(status, '500 Internal Server Error')
        self.assertEqual(json.loads(body)['error'], 'printful not configured')
        urlopen.assert_not_called()

    def test_printful_external_id_is_deterministic_and_fits_limit(self):
        session_id = 'cs_live_a' + ('b' * 58)
        first = merch.printful_external_id(session_id)
        second = merch.printful_external_id(session_id)
        self.assertEqual(first, second)
        self.assertEqual(len(first), 32)
        self.assertTrue(first.startswith('stb_'))
        self.assertNotEqual(first, merch.printful_external_id(session_id + 'x'))


DROP01_CATALOG = (
    ('drop01-tee-1', 'S', 5500, 5744860911),
    ('drop01-tee-1', 'M', 5500, 5744860913),
    ('drop01-tee-1', 'L', 5500, 5744860914),
    ('drop01-tee-1', 'XL', 5500, 5744860915),
    ('drop01-tee-1', '2XL', 5500, 5744860916),
    ('drop01-tee-2', 'S', 5500, 5744860628),
    ('drop01-tee-2', 'M', 5500, 5744860629),
    ('drop01-tee-2', 'L', 5500, 5744860630),
    ('drop01-tee-2', 'XL', 5500, 5744860631),
    ('drop01-tee-2', '2XL', 5500, 5744860632),
    ('drop01-tee-3', 'S', 5500, 5744860930),
    ('drop01-tee-3', 'M', 5500, 5744860931),
    ('drop01-tee-3', 'L', 5500, 5744860932),
    ('drop01-tee-3', 'XL', 5500, 5744860933),
    ('drop01-tee-3', '2XL', 5500, 5744860934),
    ('drop01-tee-5', 'S', 5500, 5744861050),
    ('drop01-tee-5', 'M', 5500, 5744861051),
    ('drop01-tee-5', 'L', 5500, 5744861052),
    ('drop01-tee-5', 'XL', 5500, 5744861053),
    ('drop01-tee-5', '2XL', 5500, 5744861054),
    ('drop01-jumper-1', 'S', 7900, 5744861104),
    ('drop01-jumper-1', 'M', 7900, 5744861105),
    ('drop01-jumper-1', 'L', 7900, 5744861106),
    ('drop01-jumper-1', 'XL', 7900, 5744861107),
    ('drop01-jumper-1', '2XL', 7900, 5744861108),
    ('drop01-jumper-2', 'S', 8900, 5744861140),
    ('drop01-jumper-2', 'M', 8900, 5744861141),
    ('drop01-jumper-2', 'L', 8900, 5744861142),
    ('drop01-jumper-2', 'XL', 8900, 5744861143),
    ('drop01-jumper-2', '2XL', 8900, 5744861144),
    ('drop01-jumper-5', 'S', 7900, 5744861253),
    ('drop01-jumper-5', 'M', 7900, 5744861254),
    ('drop01-jumper-5', 'L', 7900, 5744861255),
    ('drop01-jumper-5', 'XL', 7900, 5744861256),
    ('drop01-jumper-5', '2XL', 7900, 5744861257),
)


class Drop01CheckoutTests(unittest.TestCase):
    def setUp(self):
        self._saved = {key: os.environ.get(key) for key in TRACKED}
        for key in TRACKED:
            os.environ.pop(key, None)
        os.environ['MERCH_ENABLED'] = 'true'
        os.environ['STRIPE_SECRET_KEY'] = 'sk_test_example'

    def tearDown(self):
        for key, value in self._saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value

    def _checkout(self, items):
        stripe_body = {'id': 'cs_test_drop01', 'url': 'https://checkout.stripe.com/c/pay/cs_test_drop01'}
        with patch('urllib.request.urlopen', return_value=JsonResponse(stripe_body)) as urlopen:
            status, body = post_json(merch.PATH, {'items': items, **RETURN_URLS})
        posted = ''
        if urlopen.call_args:
            posted = urllib.parse.unquote_plus(urlopen.call_args.args[0].data.decode())
        return status, json.loads(body), posted, urlopen

    def test_drop01_end_constant_matches_go_live_plus_fourteen_days(self):
        self.assertEqual(merch.DROP01_ENDS_AT, '2027-01-10T00:00:00+11:00')
        self.assertTrue(merch.drop01_is_open())

    def test_checkout_uses_allowlist_prices_and_printful_variants(self):
        for sku, size, cents, variant in DROP01_CATALOG:
            with self.subTest(sku=sku, size=size):
                status, payload, posted, urlopen = self._checkout([
                    {
                        'sku': sku,
                        'colour': 'black',
                        'size': size,
                        'quantity': 1,
                        'cents': 1,
                        'price': 1,
                        'priceCents': 1,
                    },
                ])
                self.assertEqual(status, '200 OK')
                self.assertEqual(payload['url'], 'https://checkout.stripe.com/c/pay/cs_test_drop01')
                self.assertIn(f'unit_amount]={cents}', posted)
                self.assertNotIn('unit_amount]=1', posted)
                self.assertIn(f'metadata[printful_items]={variant}:1', posted)
                self.assertIn('currency]=aud', posted)
                urlopen.assert_called_once()

    def test_xxl_alias_maps_to_drop_2xl_variant(self):
        lines = merch.normalise_items([
            {'sku': 'drop01-tee-1', 'colour': 'black', 'size': 'XXL', 'quantity': 1},
        ])
        self.assertEqual(lines[0]['size'], '2XL')
        self.assertEqual(lines[0]['sync_variant_id'], 5744860916)
        self.assertEqual(lines[0]['cents'], 5500)

    def test_drop_shipping_still_uses_existing_threshold(self):
        under = merch.normalise_items([
            {'sku': 'drop01-tee-1', 'colour': 'black', 'size': 'M', 'quantity': 1},
        ])
        self.assertEqual(merch.item_subtotal_cents(under), 5500)
        self.assertEqual(merch.shipping_cents(under), 995)
        over = merch.normalise_items([
            {'sku': 'drop01-jumper-2', 'colour': 'black', 'size': 'L', 'quantity': 1},
            {'sku': 'drop01-tee-5', 'colour': 'black', 'size': 'S', 'quantity': 1},
        ])
        self.assertEqual(merch.item_subtotal_cents(over), 14400)
        self.assertEqual(merch.shipping_cents(over), 0)

    def test_closed_drop_rejects_drop_skus_and_keeps_regular_merch(self):
        with patch.object(merch, 'DROP01_ENDS_AT', '2020-01-01T00:00:00+11:00'):
            self.assertFalse(merch.drop01_is_open())
            status, body = post_json(merch.PATH, {
                'items': [{'sku': 'drop01-tee-1', 'colour': 'black', 'size': 'M', 'quantity': 1}],
                **RETURN_URLS,
            })
            self.assertEqual(status, '400 Bad Request')
            self.assertEqual(json.loads(body)['error'], 'Drop 01 is closed.')
            status, payload, posted, _ = self._checkout([
                {'sku': 'tee', 'colour': 'black', 'size': 'M', 'quantity': 1},
            ])
            self.assertEqual(status, '200 OK')
            self.assertIn('unit_amount]=4000', posted)
            self.assertEqual(payload['url'], 'https://checkout.stripe.com/c/pay/cs_test_drop01')

    def test_drop_rejects_other_colours_and_missing_size(self):
        status, body = post_json(merch.PATH, {
            'items': [{'sku': 'drop01-jumper-1', 'colour': 'navy', 'size': 'M'}],
            **RETURN_URLS,
        })
        self.assertEqual(status, '400 Bad Request')
        self.assertEqual(json.loads(body)['error'], 'That colour is not available.')
        status, body = post_json(merch.PATH, {
            'items': [{'sku': 'drop01-jumper-1', 'colour': 'black'}],
            **RETURN_URLS,
        })
        self.assertEqual(status, '400 Bad Request')
        self.assertEqual(json.loads(body)['error'], 'Choose a size.')

    def test_build_report_price_helper_is_unchanged(self):
        self.assertEqual(app.stripe_price_aud(), 500)


if __name__ == '__main__':
    unittest.main()
