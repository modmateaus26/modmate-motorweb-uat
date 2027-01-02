"""Exercise the new store, payment handoff and fulfilment with synthetic data."""
import json
import urllib.parse
from unittest import TestCase
from unittest.mock import patch

import merch
import printful_range
from test_merch import JsonResponse, RETURN_URLS, paid_session, post_json, post_raw, sign


class PublishedRangeTests(TestCase):
    def setUp(self):
        env = patch.dict('os.environ', {
            'MERCH_ENABLED': 'true',
            'STRIPE_SECRET_KEY': 'sk_test_fixture',
            'STRIPE_WEBHOOK_SECRET': 'whsec_test_example',
            printful_range.TOKEN_ENV: 'printful_stb_fixture',
            'PRINTFUL_API_TOKEN': 'printful_legacy_fixture',
        })
        env.start()
        self.addCleanup(env.stop)

    @staticmethod
    def cart(sku, size, **overrides):
        return {'sku': sku, 'colour': 'black', 'size': size, 'quantity': 1, **overrides}

    def test_all_published_sizes_check_stock_and_send_exact_stripe_prices(self):
        def provider(request, **_):
            self.assertEqual(request.get_method(), 'GET' if '/store/products/' in request.full_url else 'POST')
            if '/store/products/' in request.full_url:
                product_id = int(request.full_url.rsplit('/', 1)[-1])
                product = next(p for p in printful_range.PRODUCTS.values() if p['product_id'] == product_id)
                self.assertEqual(request.get_header('X-pf-store-id'), printful_range.STORE_ID)
                self.assertEqual(request.get_header('Authorization'), 'Bearer printful_stb_fixture')
                return JsonResponse({'code': 200, 'result': {
                    'sync_product': {'id': product_id},
                    'sync_variants': [
                        {'external_id': external, 'synced': True, 'availability_status': 'active'}
                        for external, _ in product['variants'].values()
                    ],
                }})
            self.assertEqual(request.full_url, 'https://api.stripe.com/v1/checkout/sessions')
            body = urllib.parse.parse_qs(request.data.decode())
            self.assertEqual(body['metadata[printful_store_id]'], [printful_range.STORE_ID])
            self.assertEqual(body['metadata[printful_items]'], [f'{expected_external}:1'])
            self.assertEqual(body['line_items[0][price_data][currency]'], ['aud'])
            self.assertEqual(body['line_items[0][price_data][unit_amount]'], [str(expected_price)])
            self.assertEqual(body['shipping_options[0][shipping_rate_data][fixed_amount][amount]'], ['995'])
            return JsonResponse({'id': 'cs_test_stb', 'url': 'https://checkout.stripe.com/c/pay/cs_test_stb'})

        for sku, product in printful_range.PRODUCTS.items():
            for size, (expected_external, expected_price) in product['variants'].items():
                with self.subTest(sku=sku, size=size), patch('urllib.request.urlopen', side_effect=provider) as provider_call:
                    status, _ = post_json(merch.PATH, {'items': [self.cart(sku, size, priceCents=1)], **RETURN_URLS})
                    self.assertEqual(status, '200 OK')
                    self.assertEqual(provider_call.call_count, 2)

    def test_missing_credentials_and_unavailable_variants_never_open_stripe(self):
        body = {'items': [self.cart('stb-tee', 'M')], **RETURN_URLS}
        with patch.dict('os.environ', {printful_range.TOKEN_ENV: ''}), patch('urllib.request.urlopen') as provider:
            self.assertEqual(post_json(merch.PATH, body)[0], '502 Bad Gateway')
            provider.assert_not_called()
        with patch('urllib.request.urlopen', return_value=JsonResponse({'code': 200, 'result': {
            'sync_product': {'id': 515209409},
            'sync_variants': [
                {'external_id': '6b388468315297', 'synced': True, 'availability_status': 'temporary_out_of_stock'},
            ],
        }})) as provider:
            self.assertEqual(post_json(merch.PATH, body)[0], '502 Bad Gateway')
            provider.assert_called_once()

    def test_unsupported_variants_and_mixed_stores_stop_before_network(self):
        carts = [
            [self.cart('stb-tee', '2XL')],
            [self.cart('stb-tee', '3XL')],
            [self.cart('stb-tee', 'M', colour='navy')],
            [self.cart('stb-tee', 'M'), self.cart('tee', 'M')],
        ]
        with patch('urllib.request.urlopen') as provider:
            for items in carts:
                self.assertEqual(post_json(merch.PATH, {'items': items, **RETURN_URLS})[0], '400 Bad Request')
            provider.assert_not_called()

    def test_same_store_multi_product_basket_qualifies_for_free_shipping(self):
        lines = merch.normalise_items([self.cart('stb-hoodie', '5XL'), self.cart('stb-beanie', 'one-size')])
        payload = urllib.parse.parse_qs(merch.checkout_body(lines, *RETURN_URLS.values()).decode())
        self.assertEqual(payload['metadata[printful_items]'], ['6b387fdd621e64:1|6b3884a9bb4755:1'])
        self.assertEqual(payload['shipping_options[0][shipping_rate_data][fixed_amount][amount]'], ['0'])

    def test_paid_webhook_routes_new_order_and_excludes_test_mode(self):
        session = paid_session(id='cs_live_merch_fixture', livemode=True, metadata={
            'kind': 'merch',
            'printful_items': '6b38789b82fbb7:1|6b3884a9bb4755:2',
            'printful_store_id': printful_range.STORE_ID,
        })

        def deliver():
            raw = json.dumps({'type': 'checkout.session.completed', 'data': {'object': session}}).encode()
            return post_raw('/api/stripe/webhook', raw, sign(raw))[0]

        with patch('urllib.request.urlopen', return_value=JsonResponse({'code': 200})) as provider:
            self.assertEqual(deliver(), '200 OK')
            request = provider.call_args.args[0]
            self.assertEqual(request.full_url, 'https://api.printful.com/orders?confirm=true')
            self.assertEqual(request.get_header('X-pf-store-id'), printful_range.STORE_ID)
            self.assertEqual(request.get_header('Authorization'), 'Bearer printful_stb_fixture')
            payload = json.loads(request.data)
            self.assertEqual(payload['items'], [
                {'external_variant_id': '6b38789b82fbb7', 'quantity': 1},
                {'external_variant_id': '6b3884a9bb4755', 'quantity': 2},
            ])
            self.assertEqual(payload['external_id'], merch.printful_external_id(session['id']))
            provider.reset_mock()
            session['livemode'] = False
            self.assertEqual(deliver(), '500 Internal Server Error')
            provider.assert_not_called()
