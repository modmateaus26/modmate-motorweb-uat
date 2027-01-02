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

import printful_range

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
COLOUR_NAMES = {
    'black': 'Black',
    'navy': 'Navy',
    'forest-green': 'Forest Green',
    'maroon': 'Maroon',
    'white': 'White',
    'light-blue': 'Light Blue',
    'sport-grey': 'Sport Grey',
    'sand': 'Sand',
    'spruce': 'Spruce',
    'stone': 'Stone',
    'dark-grey': 'Dark Grey',
    'cranberry': 'Cranberry',
    'lime': 'Lime',
}


def _garment_sizes(small, medium, large, extra_large, double_xl):
    return {
        'S': small,
        'M': medium,
        'L': large,
        'XL': extra_large,
        '2XL': double_xl,
    }


# Printful sync_variant_id by colour. Add a colour later with one mapping entry.
HOODIE_VARIANTS = {
    'black': _garment_sizes(5742930025, 5742930026, 5742930027, 5742930028, 5742930029),
    'navy': _garment_sizes(5744816824, 5744816932, 5744817048, 5744817151, 5744817176),
    'forest-green': _garment_sizes(5744817316, 5744817440, 5744817536, 5744817552, 5744817567),
    'maroon': _garment_sizes(5744818903, 5744819005, 5744819077, 5744819104, 5744819152),
    'white': _garment_sizes(5744824228, 5744824395, 5744824438, 5744824573, 5744824606),
    'light-blue': _garment_sizes(5744824712, 5744824794, 5744824956, 5744825080, 5744825153),
    'sport-grey': _garment_sizes(5744825475, 5744825548, 5744825565, 5744825654, 5744825696),
    'sand': _garment_sizes(5744825790, 5744825904, 5744825920, 5744826102, 5744826526),
}
TEE_VARIANTS = {
    'black': _garment_sizes(5742930727, 5742930728, 5742930729, 5742930730, 5742930731),
    'navy': _garment_sizes(5744819291, 5744819575, 5744819958, 5744820104, 5744820232),
    'forest-green': _garment_sizes(5744820427, 5744820471, 5744820496, 5744820562, 5744820656),
    'maroon': _garment_sizes(5744820788, 5744820857, 5744820956, 5744821214, 5744821235),
    'white': _garment_sizes(5744826548, 5744826663, 5744826893, 5744826923, 5744826956),
    'light-blue': _garment_sizes(5744827034, 5744827104, 5744827167, 5744827372, 5744827507),
    'sport-grey': _garment_sizes(5744827642, 5744827811, 5744827918, 5744827990, 5744828162),
    'sand': _garment_sizes(5744828211, 5744828258, 5744828486, 5744828737, 5744828766),
    'lime': _garment_sizes(5744832088, 5744832299, 5744832447, 5744832574, 5744832679),
}
CAP_VARIANTS = {
    'black': {'one-size': 5742936769},
    'navy': {'one-size': 5744821479},
    'spruce': {'one-size': 5744821526},
    'white': {'one-size': 5744828828},
    'light-blue': {'one-size': 5744828947},
    'stone': {'one-size': 5744828963},
    'dark-grey': {'one-size': 5744830304},
    'cranberry': {'one-size': 5744830476},
}
STICKER_VARIANTS = {
    'white': {
        '3x3': 5742940247,
        '4x4': 5742940250,
    },
}
MUG_VARIANTS = {
    'black': {
        '11oz': 5742943591,
        '15oz': 5742943592,
    },
}
PRODUCTS = {
    'hoodie': {
        'name': 'ShopTheBuild Build Spec Hoodie',
        'colour': 'black',
        'cents': HOODIE_CENTS,
        'variants': HOODIE_VARIANTS,
    },
    'tee': {
        'name': 'ShopTheBuild Build Spec Tee',
        'colour': 'black',
        'cents': TEE_CENTS,
        'variants': TEE_VARIANTS,
    },
    'cap': {
        'name': 'ShopTheBuild Build Spec Cap',
        'colour': 'black',
        'cents': CAP_CENTS,
        'variants': CAP_VARIANTS,
        'size_label': 'one size',
    },
    'sticker': {
        'name': 'ShopTheBuild Build Spec Sticker',
        'colour': 'white',
        'cents': STICKER_CENTS,
        'variants': STICKER_VARIANTS,
    },
    'mug': {
        'name': 'ShopTheBuild Build Spec Mug',
        'colour': 'black',
        'cents': MUG_CENTS,
        'variants': MUG_VARIANTS,
    },
}
SKU_ALIASES = {
    'jumper': 'hoodie',
    'hat': 'cap',
    'hats': 'cap',
    'stickers': 'sticker',
    'sticker-sheet': 'sticker',
    'sticker-pack': 'sticker',
    'sheet': 'sticker',
    'pack': 'sticker',
}
SIZE_ALIASES = {
    'XXL': '2XL',
    'xxl': '2XL',
    'adjustable': 'one-size',
    'one size': 'one-size',
    'onesize': 'one-size',
}
COLOUR_ALIASES = {
    'forestgreen': 'forest-green',
    'forest green': 'forest-green',
    'forest_green': 'forest-green',
    'baby-blue': 'light-blue',
    'baby blue': 'light-blue',
    'baby_blue': 'light-blue',
    'babyblue': 'light-blue',
    'light blue': 'light-blue',
    'light_blue': 'light-blue',
    'lightblue': 'light-blue',
    'grey-marle': 'sport-grey',
    'grey marle': 'sport-grey',
    'grey_marle': 'sport-grey',
    'greymarle': 'sport-grey',
    'sport grey': 'sport-grey',
    'sport_grey': 'sport-grey',
    'sportgrey': 'sport-grey',
    'volt-lime': 'lime',
    'volt lime': 'lime',
    'volt_lime': 'lime',
    'voltlime': 'lime',
    'dark grey': 'dark-grey',
    'dark_grey': 'dark-grey',
    'darkgrey': 'dark-grey',
}
PRODUCT_COLOUR_ALIASES = {
    'cap': {
        'forest-green': 'spruce',
        'sand': 'stone',
    },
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


def _canonical_colour(sku, value):
    colour = str(value or '').strip().lower().replace('_', '-')
    colour = ' '.join(colour.split())
    if colour in COLOUR_ALIASES:
        colour = COLOUR_ALIASES[colour]
    else:
        hyphenated = colour.replace(' ', '-')
        colour = COLOUR_ALIASES.get(hyphenated, hyphenated)
    return PRODUCT_COLOUR_ALIASES.get(sku, {}).get(colour, colour)


def _canonical_size(sku, value):
    size = str(value or '').strip()
    if sku == 'cap' and not size:
        return 'one-size'
    aliased = SIZE_ALIASES.get(size) or SIZE_ALIASES.get(size.upper()) or SIZE_ALIASES.get(size.lower())
    if aliased:
        return aliased
    if size.upper() in GARMENT_SIZES:
        return size.upper()
    compact = size.lower().replace(' ', '')
    if sku == 'sticker' and compact in {'3x3', '4x4'}:
        return compact
    if sku == 'mug' and compact in {'11oz', '15oz'}:
        return compact
    return size.lower() if size else ''


def _colour_name(colour):
    return COLOUR_NAMES.get(colour, colour.replace('-', ' ').title())


def _normalise_range_line(sku, raw, quantity):
    product = printful_range.PRODUCTS[sku]
    if _canonical_colour(sku, raw.get('colour') or raw.get('color') or 'black') != 'black':
        raise ValueError('That colour is not available.')
    size = str(raw.get('size') or raw.get('option') or '').strip()
    if 'one-size' in product['variants']:
        size = SIZE_ALIASES.get(size.lower(), size.lower()) if size else 'one-size'
    else:
        size = SIZE_ALIASES.get(size.upper(), size.upper())
    variant = product['variants'].get(size)
    if variant is None:
        raise ValueError('That size is not available.')
    external_id, cents = variant
    return {
        'sku': sku,
        'name': product['name'],
        'detail': 'Black, one size' if size == 'one-size' else f'Black, size {size}',
        'cents': cents,
        'quantity': quantity,
        'colour': 'black',
        'size': size,
        'external_variant_id': external_id,
        'printful_store_id': printful_range.STORE_ID,
    }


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
        quantity = _quantity(raw.get('quantity', 1))
        if quantity is None:
            raise ValueError('Quantity is not available.')
        if sku in printful_range.PRODUCTS:
            lines.append(_normalise_range_line(sku, raw, quantity))
            continue
        product = PRODUCTS.get(sku)
        if product is None:
            raise ValueError('Unknown item.')
        colour = _canonical_colour(sku, raw.get('colour') or raw.get('color') or product['colour'])
        variants = product['variants'].get(colour)
        if variants is None:
            raise ValueError('That colour is not available.')
        size = _canonical_size(sku, raw.get('size') or raw.get('option'))
        sync_variant_id = variants.get(size)
        if sync_variant_id is None:
            raise ValueError('Choose a size.')
        colour_name = _colour_name(colour)
        if sku == 'cap':
            detail = f"{colour_name}, {product.get('size_label', 'one size')}"
        elif sku in {'sticker', 'mug'}:
            detail = f"{colour_name}, {size}"
        else:
            detail = f"{colour_name}, size {size}"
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
    if len({line.get('printful_store_id', PRINTFUL_STORE_ID) for line in lines}) != 1:
        raise ValueError('Please check out the two merch ranges separately.')
    return lines


def item_subtotal_cents(lines):
    return sum(line['cents'] * line['quantity'] for line in lines)


def shipping_cents(lines):
    if item_subtotal_cents(lines) >= FREE_SHIPPING_THRESHOLD_CENTS:
        return 0
    return STANDARD_SHIPPING_CENTS


def printful_items_metadata(lines):
    if lines[0].get('printful_store_id') == printful_range.STORE_ID:
        return '|'.join(f"{line['external_variant_id']}:{line['quantity']}" for line in lines)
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
    if lines[0].get('printful_store_id') == printful_range.STORE_ID:
        fields['metadata[printful_store_id]'] = printful_range.STORE_ID
    for index, line in enumerate(lines):
        prefix = f'line_items[{index}]'
        fields[f'{prefix}[quantity]'] = str(line['quantity'])
        fields[f'{prefix}[price_data][currency]'] = 'aud'
        fields[f'{prefix}[price_data][unit_amount]'] = str(line['cents'])
        fields[f'{prefix}[price_data][product_data][name]'] = f"{line['name']} — {line['detail']}"
        fields[f'{prefix}[price_data][product_data][description]'] = shipping_name
    return urllib.parse.urlencode(fields).encode()


def _range_token():
    token = os.environ.get(printful_range.TOKEN_ENV, '').strip()
    if not token:
        raise PrintfulConfigError('New Printful store token is missing.')
    return token


def _range_get(path, token):
    request = urllib.request.Request(
        'https://api.printful.com' + path,
        headers={'Authorization': f'Bearer {token}', 'X-PF-Store-Id': printful_range.STORE_ID},
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            data = json.load(response)
        if data.get('code') != 200 or not isinstance(data.get('result'), dict):
            raise ValueError('Invalid Printful response.')
        return data['result']
    except (OSError, ValueError, AttributeError) as exc:
        raise PrintfulError('New Printful store unavailable.') from exc


def verify_range_stock(lines):
    """Recheck the exact published products before opening a new-range checkout."""
    token = _range_token()
    checked = {}
    for line in lines:
        product_id = printful_range.PRODUCTS[line['sku']]['product_id']
        if product_id not in checked:
            result = _range_get(f'/store/products/{product_id}', token)
            product = result.get('sync_product')
            variants = result.get('sync_variants')
            if not isinstance(product, dict) or product.get('id') != product_id or not isinstance(variants, list):
                raise PrintfulError('Printful returned an invalid product.')
            checked[product_id] = {
                variant.get('external_id') for variant in variants
                if isinstance(variant, dict) and variant.get('synced') is True
                and variant.get('availability_status') == 'active'
                and variant.get('is_ignored') is not True
            }
        if line['external_variant_id'] not in checked[product_id]:
            raise ValueError(f"{line['name']} ({line['size']}) is currently unavailable.")


def create_session(lines, success_url, cancel_url):
    secret = (os.environ.get('STRIPE_SECRET_KEY') or '').strip()
    if not secret:
        return None
    if lines[0].get('printful_store_id') == printful_range.STORE_ID:
        try:
            verify_range_stock(lines)
        except (PrintfulConfigError, PrintfulError) as exc:
            # The existing checkout handler responds to provider failures.
            raise ValueError('Printful checkout is temporarily unavailable.') from exc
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


def parse_printful_items(raw, store_id=PRINTFUL_STORE_ID):
    items = []
    for part in str(raw or '').split('|'):
        piece = part.strip()
        if not piece:
            continue
        if ':' not in piece:
            raise ValueError('Invalid Printful items.')
        variant, quantity = piece.split(':', 1)
        quantity = int(quantity)
        if not 1 <= quantity <= MAX_QTY:
            raise ValueError('Invalid Printful quantity.')
        if store_id == printful_range.STORE_ID:
            if variant not in printful_range.EXTERNAL_VARIANT_IDS:
                raise ValueError('Unknown Printful variant.')
            items.append({'external_variant_id': variant, 'quantity': quantity})
        else:
            items.append({'sync_variant_id': int(variant), 'quantity': quantity})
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
    meta = session.get('metadata') if isinstance(session.get('metadata'), dict) else {}
    store_id = meta.get('printful_store_id', PRINTFUL_STORE_ID)
    if store_id == printful_range.STORE_ID:
        # A Stripe sandbox event must never purchase real fulfilment.
        if session.get('livemode') is not True:
            raise PrintfulError('Live payment required for fulfilment.')
        token = _range_token()
    elif store_id == PRINTFUL_STORE_ID:
        token = (os.environ.get('PRINTFUL_API_TOKEN') or '').strip()
    else:
        raise PrintfulError('Unknown Printful store.')
    if not token:
        print(
            'PRINTFUL_API_TOKEN is not set; paid merch order cannot be submitted to Printful.',
            file=sys.stderr,
        )
        raise PrintfulConfigError('PRINTFUL_API_TOKEN is not set')
    session_id = str(session.get('id') or '').strip()
    if not session_id:
        raise PrintfulError('checkout session id missing')
    payload = {
        'external_id': printful_external_id(session_id),
        'recipient': recipient_from_session(session),
        'items': parse_printful_items(meta.get('printful_items'), store_id),
    }
    request = urllib.request.Request(
        PRINTFUL_ORDERS_URL,
        data=json.dumps(payload).encode(),
        headers={
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json',
            'X-PF-Store-Id': store_id,
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            response.read()
    except urllib.error.HTTPError as exc:
        message = _printful_error_text(exc)
        if _already_exists(exc.code, message):
            if store_id != printful_range.STORE_ID:
                return True
            existing = _range_get(f"/orders/@{payload['external_id']}", token)
            if existing.get('external_id') == payload['external_id'] and existing.get('status') in {
                'pending', 'inprocess', 'onhold', 'partial', 'fulfilled',
            }:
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
