"""ShopTheBuild merch Checkout and Printful fulfilment.

Prices are Australian cents. The Stripe key can only create Checkout Sessions,
so each line uses inline price_data. MERCH_ENABLED defaults to off.

Checkout collects an Australian shipping address and a phone number, then
charges Standard Australian Shipping unless the item subtotal is at least
A$100. Paid Checkout Sessions are submitted to Printful for fulfilment.
"""
import hashlib
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

PATH = '/api/create-merch-checkout-session'
PRINTFUL_ORDERS_URL = 'https://api.printful.com/orders?confirm=true'
PRINTFUL_STORE_ID = '19293393'

HOODIE_CENTS = 6400
TEE_CENTS = 4000
CAP_CENTS = 3000
STICKER_CENTS = 700
MUG_CENTS = 2400
STANDARD_SHIPPING_CENTS = 995
FREE_SHIPPING_THRESHOLD_CENTS = 10000

GARMENT_SIZES = ('S', 'M', 'L', 'XL', '2XL')
PRODUCTS = {
    'hoodie': {
        'name': 'ShopTheBuild Build Spec Hoodie',
        'colour': 'black',
        'colour_name': 'Black',
        'cents': HOODIE_CENTS,
        'sizes': {
            'S': 5742930025,
            'M': 5742930026,
            'L': 5742930027,
            'XL': 5742930028,
            '2XL': 5742930029,
        },
    },
    'tee': {
        'name': 'ShopTheBuild Build Spec Tee',
        'colour': 'black',
        'colour_name': 'Black',
        'cents': TEE_CENTS,
        'sizes': {
            'S': 5742930727,
            'M': 5742930728,
            'L': 5742930729,
            'XL': 5742930730,
            '2XL': 5742930731,
        },
    },
    'cap': {
        'name': 'ShopTheBuild Build Spec Cap',
        'colour': 'black',
        'colour_name': 'Black',
        'cents': CAP_CENTS,
        'sizes': {
            'one-size': 5742936769,
        },
        'size_label': 'one size',
    },
    'sticker': {
        'name': 'ShopTheBuild Build Spec Sticker',
        'colour': 'white',
        'colour_name': 'White',
        'cents': STICKER_CENTS,
        'sizes': {
            '3x3': 5742940247,
            '4x4': 5742940250,
        },
    },
    'mug': {
        'name': 'ShopTheBuild Build Spec Mug',
        'colour': 'black',
        'colour_name': 'Black',
        'cents': MUG_CENTS,
        'sizes': {
            '11oz': 5742943591,
            '15oz': 5742943592,
        },
    },
}
SKU_ALIASES = {
    'jumper': 'hoodie',
}
SIZE_ALIASES = {
    'XXL': '2XL',
    'xxl': '2XL',
    'adjustable': 'one-size',
}
AU_STATE_CODES = {
    'ACT': 'ACT',
    'NSW': 'NSW',
    'NT': 'NT',
    'QLD': 'QLD',
    'SA': 'SA',
    'TAS': 'TAS',
    'VIC': 'VIC',
    'WA': 'WA',
    'AUSTRALIAN CAPITAL TERRITORY': 'ACT',
    'NEW SOUTH WALES': 'NSW',
    'NORTHERN TERRITORY': 'NT',
    'QUEENSLAND': 'QLD',
    'SOUTH AUSTRALIA': 'SA',
    'TASMANIA': 'TAS',
    'VICTORIA': 'VIC',
    'WESTERN AUSTRALIA': 'WA',
}
MAX_QTY = 10
MAX_LINES = 10
_TRUE = {'1', 'true', 'yes', 'on'}


class PrintfulConfigError(Exception):
    """PRINTFUL_API_TOKEN is missing, so a paid merch order cannot be submitted."""


class PrintfulError(Exception):
    """Printful rejected or could not accept a paid merch order."""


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


def _canonical_sku(value):
    sku = str(value or '').strip().lower()
    return SKU_ALIASES.get(sku, sku)


def _canonical_size(sku, value):
    size = str(value or '').strip()
    if sku == 'cap' and not size:
        return 'one-size'
    aliased = SIZE_ALIASES.get(size) or SIZE_ALIASES.get(size.upper())
    if aliased:
        return aliased
    if size.upper() in GARMENT_SIZES:
        return size.upper()
    return size.lower() if size else ''


def normalise_items(items):
    """Return chargeable lines, or raise ValueError with a short message."""
    if not isinstance(items, list) or not items:
        raise ValueError('Choose at least one item.')
    if len(items) > MAX_LINES:
        raise ValueError('Too many items.')
    lines = []
    for raw in items:
        if not isinstance(raw, dict):
            raise ValueError('Invalid item.')
        sku = _canonical_sku(raw.get('sku') or raw.get('id'))
        product = PRODUCTS.get(sku)
        if product is None:
            raise ValueError('Unknown item.')
        colour = str(raw.get('colour') or raw.get('color') or product['colour']).strip().lower()
        if colour != product['colour']:
            raise ValueError('Choose a colour.')
        quantity = _quantity(raw.get('quantity', 1))
        if quantity is None:
            raise ValueError('Quantity is not available.')
        size = _canonical_size(sku, raw.get('size') or raw.get('option'))
        sync_variant_id = product['sizes'].get(size)
        if sync_variant_id is None:
            raise ValueError('Choose a size.')
        if sku == 'cap':
            detail = f"{product['colour_name']}, {product.get('size_label', 'one size')}"
        elif sku in {'sticker', 'mug'}:
            detail = f"{product['colour_name']}, {size}"
        else:
            detail = f"{product['colour_name']}, size {size}"
        lines.append({
            'sku': sku,
            'name': product['name'],
            'detail': detail,
            'cents': product['cents'],
            'quantity': quantity,
            'colour': colour,
            'size': size,
            'sync_variant_id': sync_variant_id,
        })
    return lines


def item_subtotal_cents(lines):
    return sum(line['cents'] * line['quantity'] for line in lines)


def shipping_cents(lines):
    if item_subtotal_cents(lines) >= FREE_SHIPPING_THRESHOLD_CENTS:
        return 0
    return STANDARD_SHIPPING_CENTS


def printful_items_metadata(lines):
    return '|'.join(f"{line['sync_variant_id']}:{line['quantity']}" for line in lines)


def items_summary(lines):
    return '|'.join(
        f"{line['sku']}:{line['colour']}:{line['size']}:{line['quantity']}"
        for line in lines
    )[:450]


def checkout_body(lines, success_url, cancel_url):
    shipping = shipping_cents(lines)
    shipping_name = (
        'Free Australian Shipping' if shipping == 0 else 'Standard Australian Shipping'
    )
    fields = {
        'mode': 'payment',
        'success_url': success_url,
        'cancel_url': cancel_url,
        'shipping_address_collection[allowed_countries][0]': 'AU',
        'phone_number_collection[enabled]': 'true',
        'custom_text[shipping_address][message]': (
            'We post within Australia. A phone number is required for courier delivery.'
        ),
        'metadata[kind]': 'merch',
        'metadata[printful_items]': printful_items_metadata(lines),
        'metadata[items]': items_summary(lines),
        'shipping_options[0][shipping_rate_data][type]': 'fixed_amount',
        'shipping_options[0][shipping_rate_data][fixed_amount][amount]': str(shipping),
        'shipping_options[0][shipping_rate_data][fixed_amount][currency]': 'aud',
        'shipping_options[0][shipping_rate_data][display_name]': shipping_name,
    }
    for index, line in enumerate(lines):
        prefix = f'line_items[{index}]'
        fields[f'{prefix}[quantity]'] = str(line['quantity'])
        fields[f'{prefix}[price_data][currency]'] = 'aud'
        fields[f'{prefix}[price_data][unit_amount]'] = str(line['cents'])
        fields[f'{prefix}[price_data][product_data][name]'] = f"{line['name']} — {line['detail']}"
        fields[f'{prefix}[price_data][product_data][description]'] = shipping_name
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


def printful_external_id(session_id):
    """Deterministic 32-character Printful external_id for a Stripe session."""
    digest = hashlib.sha256(str(session_id or '').encode()).hexdigest()[:28]
    return 'stb_' + digest


def au_state_code(value):
    raw = str(value or '').strip()
    if not raw:
        return ''
    compact = ' '.join(raw.replace('.', ' ').split()).upper()
    return AU_STATE_CODES.get(compact, compact if compact in AU_STATE_CODES.values() else raw)


def parse_printful_items(raw):
    items = []
    for part in str(raw or '').split('|'):
        piece = part.strip()
        if not piece:
            continue
        if ':' not in piece:
            raise ValueError('Invalid Printful items.')
        variant, quantity = piece.split(':', 1)
        items.append({
            'sync_variant_id': int(variant),
            'quantity': int(quantity),
        })
    if not items:
        raise ValueError('Invalid Printful items.')
    return items


def _shipping_details(session):
    details = session.get('shipping_details')
    if isinstance(details, dict) and details:
        return details
    collected = session.get('collected_information')
    if isinstance(collected, dict):
        nested = collected.get('shipping_details')
        if isinstance(nested, dict) and nested:
            return nested
    return {}


def recipient_from_session(session):
    shipping = _shipping_details(session)
    address = shipping.get('address') if isinstance(shipping.get('address'), dict) else {}
    customer = session.get('customer_details') if isinstance(session.get('customer_details'), dict) else {}
    recipient = {
        'name': str(shipping.get('name') or customer.get('name') or '').strip(),
        'address1': str(address.get('line1') or '').strip(),
        'city': str(address.get('city') or '').strip(),
        'state_code': au_state_code(address.get('state')),
        'country_code': 'AU',
        'zip': str(address.get('postal_code') or address.get('zip') or '').strip(),
        'email': str(customer.get('email') or shipping.get('email') or '').strip(),
    }
    address2 = str(address.get('line2') or '').strip()
    if address2:
        recipient['address2'] = address2
    phone = str(
        shipping.get('phone') or customer.get('phone') or ''
    ).strip()
    if phone:
        recipient['phone'] = phone
    if not recipient['name'] or not recipient['address1'] or not recipient['city'] or not recipient['zip']:
        raise PrintfulError('shipping address incomplete')
    if not recipient['state_code']:
        raise PrintfulError('shipping state missing')
    return recipient


def _printful_error_text(exc):
    try:
        body = exc.read()
    except Exception:
        body = b''
    try:
        exc.close()
    except Exception:
        pass
    if isinstance(body, bytes):
        return body.decode('utf-8', 'replace')
    return str(body or '')


def _already_exists(status, message):
    if status not in (400, 409):
        return False
    text = str(message or '').lower()
    return 'external_id' in text or 'already exists' in text


def submit_printful_order(session):
    token = (os.environ.get('PRINTFUL_API_TOKEN') or '').strip()
    if not token:
        print(
            'PRINTFUL_API_TOKEN is not set; paid merch order cannot be submitted to Printful.',
            file=sys.stderr,
        )
        raise PrintfulConfigError('PRINTFUL_API_TOKEN is not set')
    session_id = str(session.get('id') or '').strip()
    if not session_id:
        raise PrintfulError('checkout session id missing')
    meta = session.get('metadata') if isinstance(session.get('metadata'), dict) else {}
    payload = {
        'external_id': printful_external_id(session_id),
        'recipient': recipient_from_session(session),
        'items': parse_printful_items(meta.get('printful_items')),
    }
    request = urllib.request.Request(
        PRINTFUL_ORDERS_URL,
        data=json.dumps(payload).encode(),
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'X-PF-Store-Id': PRINTFUL_STORE_ID,
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
    except urllib.error.HTTPError as exc:
        message = _printful_error_text(exc)
        if _already_exists(exc.code, message):
            return True
        raise PrintfulError(f'Printful order failed ({exc.code})') from exc
    except (OSError, ValueError) as exc:
        raise PrintfulError('Printful order failed') from exc
    return True


def fulfil_paid_session(session):
    """Submit a paid merch Checkout Session to Printful. Duplicate ids succeed."""
    if not isinstance(session, dict):
        raise PrintfulError('invalid checkout session')
    return submit_printful_order(session)
