"""ShopTheBuild merch Checkout.

Prices are Australian cents and must match frontend/merch-config.js on the
frontend-site branch. The Stripe key can only create Checkout Sessions, so
each line uses inline price_data. MERCH_ENABLED defaults to off.

These prices are for the item only. Shipping is extra and paid by the buyer.
Checkout collects a shipping address limited to Australia and does not add a
shipping charge.
"""
import json
import os
import urllib.parse
import urllib.request

PATH = '/api/create-merch-checkout-session'

# Keep these amounts identical to frontend/merch-config.js.
JUMPER_CENTS = 6400
TEE_CENTS = 4000
CAP_CENTS = 3000
STICKER_SINGLE_CENTS = 400
STICKER_PACK_CENTS = 1200

GARMENT_COLOURS = (
    'baby-blue', 'white', 'black', 'grey-marle', 'navy',
    'forest-green', 'maroon', 'sand', 'volt-lime',
)
STICKER_COLOURS = ('baby-blue', 'white', 'black')
SIZES = ('S', 'M', 'L', 'XL', 'XXL')
COLOUR_NAMES = {
    'baby-blue': 'Baby Blue',
    'white': 'White',
    'black': 'Black',
    'grey-marle': 'Grey Marle',
    'navy': 'Navy',
    'forest-green': 'Forest Green',
    'maroon': 'Maroon',
    'sand': 'Sand',
    'volt-lime': 'Volt Lime',
}
PRODUCTS = {
    'jumper': {
        'name': 'ShopTheBuild sleeve-print jumper',
        'colours': GARMENT_COLOURS,
        'sizes': SIZES,
        'cents': JUMPER_CENTS,
    },
    'tee': {
        'name': 'ShopTheBuild tee',
        'colours': GARMENT_COLOURS,
        'sizes': SIZES,
        'cents': TEE_CENTS,
    },
    'cap': {
        'name': 'ShopTheBuild cap',
        'colours': GARMENT_COLOURS,
        'sizes': ('adjustable',),
        'cents': CAP_CENTS,
        'size_label': 'one size, adjustable',
    },
    'stickers': {
        'name': 'ShopTheBuild stickers',
        'colours': STICKER_COLOURS,
        'options': {
            'single': STICKER_SINGLE_CENTS,
            '5-pack': STICKER_PACK_CENTS,
        },
    },
}
SHIPPING_NOTE = 'Shipping is extra and paid by the buyer.'
MAX_QTY = 5
MAX_LINES = 8
_TRUE = {'1', 'true', 'yes', 'on'}


def merch_enabled():
    raw = os.environ.get('MERCH_ENABLED')
    if raw is None or str(raw).strip() == '':
        return False
    return str(raw).strip().lower() in _TRUE


def _quantity(value):
    try:
        quantity = int(value)
    except (TypeError, ValueError):
        return None
    if quantity < 1 or quantity > MAX_QTY:
        return None
    return quantity


def normalise_items(items):
    """Return chargeable lines, or raise ValueError with a short message."""
    if not isinstance(items, list) or not items or len(items) > MAX_LINES:
        raise ValueError('Choose at least one item.')
    lines = []
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError('Invalid item.')
        sku = str(raw.get('sku') or '').strip()
        product = PRODUCTS.get(sku)
        if product is None:
            raise ValueError('Unknown item.')
        colour = str(raw.get('colour') or raw.get('color') or '').strip()
        if colour not in product['colours']:
            raise ValueError('Choose a colour.')
        quantity = _quantity(raw.get('quantity', 1))
        if quantity is None:
            raise ValueError('Quantity is not available.')
        colour_name = COLOUR_NAMES[colour]
        if 'options' in product:
            option = str(raw.get('option') or '').strip()
            if option not in product['options']:
                raise ValueError('Choose an option.')
            cents = product['options'][option]
            detail = f'{colour_name}, {option}'
            size = ''
        else:
            size = str(raw.get('size') or '').strip()
            if sku == 'cap' and not size:
                size = 'adjustable'
            if size not in product['sizes']:
                raise ValueError('Choose a size.')
            cents = product['cents']
            if size == 'adjustable':
                detail = f"{colour_name}, {product.get('size_label', 'one size, adjustable')}"
            else:
                detail = f'{colour_name}, size {size}'
            option = ''
        lines.append({
            'sku': sku,
            'name': product['name'],
            'detail': detail,
            'cents': cents,
            'quantity': quantity,
            'colour': colour,
            'size': size,
            'option': option,
        })
    return lines


def checkout_body(lines, success_url, cancel_url):
    fields = {
        'mode': 'payment',
        'success_url': success_url,
        'cancel_url': cancel_url,
        'shipping_address_collection[allowed_countries][0]': 'AU',
        'custom_text[shipping_address][message]': (
            'Shipping is extra and paid by the buyer. We post within Australia.'
        ),
        'metadata[kind]': 'merch',
    }
    summary = []
    for index, line in enumerate(lines):
        prefix = f'line_items[{index}]'
        fields[f'{prefix}[quantity]'] = str(line['quantity'])
        fields[f'{prefix}[price_data][currency]'] = 'aud'
        fields[f'{prefix}[price_data][unit_amount]'] = str(line['cents'])
        fields[f'{prefix}[price_data][product_data][name]'] = f"{line['name']} — {line['detail']}"
        fields[f'{prefix}[price_data][product_data][description]'] = SHIPPING_NOTE
        summary.append(
            f"{line['sku']}:{line['colour']}:{line['size'] or line['option']}:{line['quantity']}"
        )
    fields['metadata[items]'] = '|'.join(summary)[:450]
    return urllib.parse.urlencode(fields).encode()


def create_session(lines, success_url, cancel_url):
    secret = (os.environ.get('STRIPE_SECRET_KEY') or '').strip()
    if not secret:
        return None
    request = urllib.request.Request(
        'https://api.stripe.com/v1/checkout/sessions',
        data=checkout_body(lines, success_url, cancel_url),
        headers={
            'Authorization': f'Bearer {secret}',
            'Content-Type': 'application/x-www-form-urlencoded',
        },
        method='POST',
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode())
    if not data.get('url'):
        raise ValueError('stripe checkout missing url')
    return data
