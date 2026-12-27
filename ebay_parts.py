"""eBay Australia parts search for a selected vehicle.

Uses the Browse API item_summary/search method with marketplace EBAY_AU,
a parts category id, and compatibility_filter Year/Make/Model (plus Trim
and Engine when given). An OAuth client-credentials application token is
cached until shortly before it expires.

EBAY_PARTS_ENABLED must be the string true, and the client id, secret and
campaign id must be present, or the endpoint returns a disabled payload
and never calls eBay. Secrets are not written to logs or responses.
"""
import base64
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque

PATH = '/api/vehicle-parts'
MARKETPLACE_ID = 'EBAY_AU'
OAUTH_SCOPE = 'https://api.ebay.com/oauth/api_scope'
CACHE_TTL_SECONDS = 15 * 60
TOKEN_SKEW_SECONDS = 60
SEARCH_LIMIT = 12
_MAX_CACHE_ENTRIES = 256
_RATE_WINDOW_SECONDS = 60
_RATE_MAX_IPS = 10000
_DEFAULT_RATE_LIMIT = 30

# eBay Australia category tree 15, Car & Truck Parts & Accessories.
# Parent ids match the Browse API compatibility example (33559 Brakes).
# Filters has no single parent on AU, so Air Filters is the compatibility leaf.
CATEGORIES = {
    'brakes': {'id': '33559', 'q': 'brakes', 'label': 'Brakes'},
    'suspension': {'id': '33579', 'q': 'suspension', 'label': 'Suspension'},
    'intake': {'id': '33549', 'q': 'intake', 'label': 'Intake'},
    'exhaust': {'id': '33605', 'q': 'exhaust', 'label': 'Exhaust'},
    'lighting': {'id': '33707', 'q': 'lights', 'label': 'Lighting'},
    'wheels': {'id': '33743', 'q': 'wheels', 'label': 'Wheels'},
    'cooling': {'id': '33599', 'q': 'radiator', 'label': 'Cooling'},
    'filters': {'id': '33659', 'q': 'filter', 'label': 'Filters'},
}

YEAR_RE = re.compile(r'^(?:18|19|20)\d{2}$')
CAMPAIGN_RE = re.compile(r'^[0-9]{10}$')
SAFE_TEXT_RE = re.compile(r"^[\w .,'’()\/+_&:-]{1,80}$", re.UNICODE)
QUERY_RE = re.compile(r"^[\w .,'’()\/+_&:-]{1,100}$", re.UNICODE)

_LOCK = threading.Lock()
_TOKEN = {'value': '', 'expires_at': 0.0, 'env': ''}
_CACHE = {}
_RATE_HITS = {}


def _env(name):
    return (os.environ.get(name) or '').strip()


def ebay_env():
    value = _env('EBAY_ENV').lower() or 'production'
    if value in {'production', 'sandbox'}:
        return value
    return ''


def api_root():
    if ebay_env() == 'sandbox':
        return 'https://api.sandbox.ebay.com'
    return 'https://api.ebay.com'


def credentials_ready():
    return bool(
        _env('EBAY_CLIENT_ID')
        and _env('EBAY_CLIENT_SECRET')
        and CAMPAIGN_RE.fullmatch(_env('EBAY_CAMPAIGN_ID'))
        and ebay_env()
    )


def parts_enabled():
    return _env('EBAY_PARTS_ENABLED').lower() == 'true' and credentials_ready()


def disabled_payload():
    return {
        'enabled': False,
        'marketplace': MARKETPLACE_ID,
        'parts': [],
    }


def rate_limit():
    raw = _env('EBAY_PARTS_RATE_LIMIT_PER_MINUTE') or str(_DEFAULT_RATE_LIMIT)
    try:
        value = int(raw)
    except (TypeError, ValueError):
        return _DEFAULT_RATE_LIMIT
    if value < 1:
        return _DEFAULT_RATE_LIMIT
    return min(value, 100000)


def clear_state():
    with _LOCK:
        _TOKEN['value'] = ''
        _TOKEN['expires_at'] = 0.0
        _TOKEN['env'] = ''
        _CACHE.clear()
        _RATE_HITS.clear()


def _prune_rate_limits(now):
    if len(_RATE_HITS) < _RATE_MAX_IPS:
        return
    cutoff = now - _RATE_WINDOW_SECONDS
    expired = [ip for ip, hits in _RATE_HITS.items() if not hits or hits[-1] <= cutoff]
    for ip in expired:
        del _RATE_HITS[ip]
    if len(_RATE_HITS) >= _RATE_MAX_IPS:
        oldest = min(_RATE_HITS, key=lambda ip: _RATE_HITS[ip][-1] if _RATE_HITS[ip] else 0)
        del _RATE_HITS[oldest]


def allow_request(ip):
    limit = rate_limit()
    now = time.monotonic()
    with _LOCK:
        hits = _RATE_HITS.get(ip)
        if hits is None:
            _prune_rate_limits(now)
            hits = deque()
            _RATE_HITS[ip] = hits
        cutoff = now - _RATE_WINDOW_SECONDS
        while hits and hits[0] <= cutoff:
            hits.popleft()
        if len(hits) >= limit:
            return False
        hits.append(now)
        return True


def _first(params, name):
    values = params.get(name) or []
    if len(values) != 1:
        return ''
    return str(values[0] or '').strip()


def _clean_text(value, pattern=SAFE_TEXT_RE):
    text = re.sub(r'\s+', ' ', str(value or '')).strip()
    if not text or not pattern.fullmatch(text):
        return ''
    return text


def parse_query(params):
    """Return a normalised query dict, or an error string."""
    make = _clean_text(_first(params, 'make'))
    model = _clean_text(_first(params, 'model'))
    year = _first(params, 'year')
    year_match = re.search(r'(?:18|19|20)\d{2}', year)
    year = year_match.group(0) if year_match else ''
    if year and not YEAR_RE.fullmatch(year):
        year = ''
    category = (_first(params, 'category') or 'brakes').strip().lower()
    keyword = _clean_text(_first(params, 'q'), QUERY_RE)
    trim = _clean_text(_first(params, 'trim'))
    engine = _clean_text(_first(params, 'engine'))
    if not make or not model or not year:
        return None, 'Provide make, model and year.'
    if category not in CATEGORIES:
        return None, 'Choose a supported parts category.'
    if _first(params, 'q') and not keyword:
        return None, 'Search text is not valid.'
    if _first(params, 'trim') and not trim:
        return None, 'Trim is not valid.'
    if _first(params, 'engine') and not engine:
        return None, 'Engine is not valid.'
    spec = CATEGORIES[category]
    return {
        'make': make,
        'model': model,
        'year': year,
        'category': category,
        'category_id': spec['id'],
        'q': keyword or spec['q'],
        'trim': trim,
        'engine': engine,
    }, None


def compatibility_filter(query):
    parts = [
        'Year:' + query['year'],
        'Make:' + query['make'],
        'Model:' + query['model'],
    ]
    if query.get('trim'):
        parts.append('Trim:' + query['trim'])
    if query.get('engine'):
        parts.append('Engine:' + query['engine'])
    return ';'.join(parts)


def cache_key(query):
    return (
        ebay_env(),
        query['make'].lower(),
        query['model'].lower(),
        query['year'],
        query['category'],
        query['q'].lower(),
        query.get('trim', '').lower(),
        query.get('engine', '').lower(),
        _env('EBAY_CAMPAIGN_ID'),
    )


def cached_payload(query):
    key = cache_key(query)
    now = time.monotonic()
    with _LOCK:
        hit = _CACHE.get(key)
        if not hit:
            return None
        stored_at, payload = hit
        if now - stored_at >= CACHE_TTL_SECONDS:
            del _CACHE[key]
            return None
        return payload


def store_payload(query, payload):
    key = cache_key(query)
    now = time.monotonic()
    with _LOCK:
        if len(_CACHE) >= _MAX_CACHE_ENTRIES:
            oldest = min(_CACHE, key=lambda item: _CACHE[item][0])
            del _CACHE[oldest]
        _CACHE[key] = (now, payload)


def _read_json(response, limit=262144):
    data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError('oversized ebay response')
    payload = json.loads(data.decode())
    if not isinstance(payload, dict):
        raise ValueError('unexpected ebay response')
    return payload


def fetch_token():
    """Return a cached application token, minting a new one when needed."""
    now = time.time()
    env_name = ebay_env()
    with _LOCK:
        if (
            _TOKEN['value']
            and _TOKEN['env'] == env_name
            and now < _TOKEN['expires_at']
        ):
            return _TOKEN['value']
    client_id = _env('EBAY_CLIENT_ID')
    client_secret = _env('EBAY_CLIENT_SECRET')
    if not client_id or not client_secret or not env_name:
        raise ValueError('ebay credentials missing')
    basic = base64.b64encode(f'{client_id}:{client_secret}'.encode()).decode()
    body = urllib.parse.urlencode({
        'grant_type': 'client_credentials',
        'scope': OAUTH_SCOPE,
    }).encode()
    request = urllib.request.Request(
        api_root() + '/identity/v1/oauth2/token',
        data=body,
        headers={
            'Content-Type': 'application/x-www-form-urlencoded',
            'Authorization': 'Basic ' + basic,
        },
        method='POST',
    )
    with urllib.request.urlopen(request, timeout=12) as response:
        payload = _read_json(response, 65536)
    token = str(payload.get('access_token') or '').strip()
    try:
        expires_in = int(payload.get('expires_in') or 0)
    except (TypeError, ValueError):
        expires_in = 0
    if not token or expires_in < 1:
        raise ValueError('ebay token missing')
    with _LOCK:
        _TOKEN['value'] = token
        _TOKEN['expires_at'] = time.time() + max(expires_in - TOKEN_SKEW_SECONDS, 1)
        _TOKEN['env'] = env_name
    return token


def search_url(query):
    params = {
        'q': query['q'],
        'category_ids': query['category_id'],
        'compatibility_filter': compatibility_filter(query),
        'limit': str(SEARCH_LIMIT),
    }
    return api_root() + '/buy/browse/v1/item_summary/search?' + urllib.parse.urlencode(params)


def search_headers(token):
    campaign = _env('EBAY_CAMPAIGN_ID')
    return {
        'Authorization': 'Bearer ' + token,
        'X-EBAY-C-MARKETPLACE-ID': MARKETPLACE_ID,
        'X-EBAY-C-ENDUSERCTX': 'affiliateCampaignId=' + campaign,
        'Accept': 'application/json',
        'Accept-Language': 'en-AU',
    }


def _price(item):
    price = item.get('price') if isinstance(item.get('price'), dict) else {}
    value = str(price.get('value') or '').strip()
    currency = str(price.get('currency') or '').strip().upper()
    if not value or not re.fullmatch(r'[0-9]+(?:\.[0-9]{1,2})?', value):
        return '', ''
    if not re.fullmatch(r'[A-Z]{3}', currency):
        currency = 'AUD'
    return value, currency


def _image(item):
    image = item.get('image') if isinstance(item.get('image'), dict) else {}
    url = str(image.get('imageUrl') or '').strip()
    if url.startswith('https://'):
        return url
    return ''


def _affiliate_url(item):
    url = str(item.get('itemAffiliateWebUrl') or '').strip()
    if url.startswith('https://'):
        return url
    return ''


def slim_item(item):
    if not isinstance(item, dict):
        return None
    title = str(item.get('title') or '').strip()
    url = _affiliate_url(item)
    match = str(item.get('compatibilityMatch') or '').strip().upper()
    if match not in {'EXACT', 'POSSIBLE'}:
        if item.get('compatibilityProperties'):
            match = 'POSSIBLE'
        else:
            return None
    price, currency = _price(item)
    if not title or not url:
        return None
    return {
        'title': title[:200],
        'price': price,
        'currency': currency,
        'image': _image(item),
        'condition': str(item.get('condition') or '').strip()[:40],
        'compatibilityMatch': match,
        'url': url,
    }


def slim_results(payload, query):
    items = payload.get('itemSummaries') if isinstance(payload, dict) else None
    parts = []
    if isinstance(items, list):
        for item in items:
            slim = slim_item(item)
            if slim:
                parts.append(slim)
    return {
        'enabled': True,
        'marketplace': MARKETPLACE_ID,
        'vehicle': {
            'make': query['make'],
            'model': query['model'],
            'year': query['year'],
            'trim': query.get('trim') or '',
            'engine': query.get('engine') or '',
        },
        'category': query['category'],
        'query': query['q'],
        'parts': parts,
    }


def search_parts(query):
    cached = cached_payload(query)
    if cached is not None:
        return cached
    token = fetch_token()
    request = urllib.request.Request(
        search_url(query),
        headers=search_headers(token),
        method='GET',
    )
    try:
        with urllib.request.urlopen(request, timeout=12) as response:
            payload = _read_json(response)
    except urllib.error.HTTPError as exc:
        if exc.code == 401:
            with _LOCK:
                _TOKEN['value'] = ''
                _TOKEN['expires_at'] = 0.0
            token = fetch_token()
            retry = urllib.request.Request(
                search_url(query),
                headers=search_headers(token),
                method='GET',
            )
            with urllib.request.urlopen(retry, timeout=12) as response:
                payload = _read_json(response)
        else:
            try:
                exc.read(65536)
            except Exception:
                pass
            exc.close()
            raise
    result = slim_results(payload, query)
    store_payload(query, result)
    return result


def handle(environ, reply, client_ip):
    method = environ.get('REQUEST_METHOD') or 'GET'
    if method == 'OPTIONS':
        return reply('204 No Content', {}, (
            ('Access-Control-Allow-Methods', 'GET, OPTIONS'),
            ('Access-Control-Allow-Headers', 'Content-Type'),
            ('Access-Control-Max-Age', '600'),
        ))
    if method != 'GET':
        return reply('405 Method Not Allowed', {'error': 'Use GET.'})
    if not parts_enabled():
        return reply('200 OK', disabled_payload())
    if not allow_request(client_ip(environ)):
        return reply(
            '429 Too Many Requests',
            {'error': 'Too many parts searches. Try again in a minute.'},
            (('Retry-After', '60'),),
        )
    params = urllib.parse.parse_qs(environ.get('QUERY_STRING', ''), keep_blank_values=False)
    if not params:
        return reply('200 OK', {
            'enabled': True,
            'marketplace': MARKETPLACE_ID,
            'parts': [],
            'needsVehicle': True,
        })
    query, error = parse_query(params)
    if error:
        return reply('400 Bad Request', {'enabled': True, 'error': error, 'parts': []})
    try:
        return reply('200 OK', search_parts(query))
    except urllib.error.HTTPError:
        return reply('502 Bad Gateway', {'enabled': True, 'error': 'eBay could not complete the parts search.', 'parts': []})
    except (OSError, ValueError, KeyError, json.JSONDecodeError, UnicodeDecodeError):
        return reply('503 Service Unavailable', {'enabled': True, 'error': 'The eBay parts search is unavailable.', 'parts': []})
