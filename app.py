"""WSGI service for the ModMate MotorWeb lookup.

UAT behaviour is the default: the MotorWeb UAT base URL, the test-plate
allowlist, and the existing MOTORWEB_UAT_P12_BASE64 / MOTORWEB_UAT_PASSWORD
certificate variables. Production overrides those with environment variables
and can boot before a certificate is installed.
"""
import base64
import hashlib
import hmac
import json
import os
import re
import secrets
import ssl
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import deque
from functools import lru_cache
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.serialization.pkcs12 import load_key_and_certificates

import ebay_parts
import merch

ALLOWED_ORIGINS = {
    'https://modmate-australia.jaymonengineering.chatgpt.site',
    'https://shopthebuild-frontend.onrender.com',
    'https://shopthebuild.online',
    'https://www.shopthebuild.online',
    'https://shopthebuild.com.au',
    'https://www.shopthebuild.com.au',
}
DEFAULT_ORIGIN = 'https://www.shopthebuild.com.au'
DEFAULT_BASE_URL = 'https://robot.uat.motorweb.com.au/b2b/autodescription/generate/xml/1.1'
LOOKUP_PATH = '/api/motorweb/lookup'
JURISDICTIONS = frozenset({'ACT', 'NSW', 'NT', 'QLD', 'SA', 'TAS', 'VIC', 'WA'})
VIN_RE = re.compile(r'^[A-HJ-NPR-Z0-9]{17}$')
PLATE_RE = re.compile(r'^[A-Z0-9]{1,10}$')
IP_RE = re.compile(r'^[0-9A-Fa-f:.]+$')
# Limit the public UAT interface to the examples supplied by MotorWeb.
TEST_VEHICLES = {
    ('QLD', 'CB03'): '6G1FF4EP0FL101726',
    ('VIC', '1YN8GM'): 'MPATFS40JPG013755',
    ('VIC', '249'): 'SCBFE63W3HC062326',
    ('VIC', '2DB3YO'): 'SHHFK28409U200136',
    ('VIC', 'AWT203'): 'ZFFLJ65D000168050',
    ('VIC', 'ZR22'): 'WDB4632762X319349',
    ('WA', '1FCJ071'): 'KNANC81BMS6470731',
    ('WA', '60KBC'): 'WBA36GP060N364319',
}
_RATE_WINDOW_SECONDS = 60
_RATE_MAX_IPS = 10000
_RATE_LOCK = threading.Lock()
_RATE_HITS = {}
_TRUE_VALUES = {'1', 'true', 'yes', 'on'}
_FALSE_VALUES = {'0', 'false', 'no', 'off'}


def env_flag(name, default):
    raw = os.environ.get(name)
    if raw is None or raw.strip() == '':
        return default
    value = raw.strip().lower()
    if value in _TRUE_VALUES:
        return True
    if value in _FALSE_VALUES:
        return False
    return default


def _password(name):
    if name not in os.environ:
        return None
    value = os.environ[name]
    if value.strip() == '':
        return None
    return value


def credentials():
    """Return (p12_base64, password), preferring the production variable names."""
    encoded = (os.environ.get('MOTORWEB_P12_BASE64') or '').strip()
    if not encoded:
        encoded = (os.environ.get('MOTORWEB_UAT_P12_BASE64') or '').strip()
    password = _password('MOTORWEB_P12_PASSWORD')
    if password is None:
        password = _password('MOTORWEB_UAT_PASSWORD')
    if not encoded or password is None:
        return None
    return encoded, password


def motorweb_active():
    return env_flag('MOTORWEB_ENABLED', True) and credentials() is not None


def motorweb_base_url():
    raw = os.environ.get('MOTORWEB_BASE_URL', '').strip().rstrip('/')
    return raw or DEFAULT_BASE_URL


def plate_allowlist_enabled():
    return env_flag('PLATE_ALLOWLIST_ENABLED', True)


def lookup_rate_limit():
    raw = os.environ.get('LOOKUP_RATE_LIMIT_PER_MINUTE', '30')
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return 30
    if value < 1:
        return 30
    return min(value, 100000)


def _clean_ip(value):
    value = (value or '').strip()
    if not value or len(value) > 64 or not IP_RE.fullmatch(value):
        return ''
    return value


def client_ip(environ):
    # App Platform puts the real client address in do-connecting-ip.
    # X-Forwarded-For is the platform ingress address there, so it is only a fallback.
    connecting = _clean_ip(environ.get('HTTP_DO_CONNECTING_IP', ''))
    if connecting:
        return connecting
    forwarded = environ.get('HTTP_X_FORWARDED_FOR', '')
    if forwarded:
        ip = _clean_ip(forwarded.split(',')[0])
        if ip:
            return ip
    return _clean_ip(environ.get('REMOTE_ADDR', '')) or 'unknown'


def clear_rate_limits():
    with _RATE_LOCK:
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


def allow_lookup(ip):
    limit = lookup_rate_limit()
    now = time.monotonic()
    with _RATE_LOCK:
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


CHECKOUT_PATH = '/api/create-checkout-session'
WEBHOOK_PATH = '/api/stripe/webhook'
UNLOCK_PATH = '/api/report-unlock'
_PAYWALL_LOCK = threading.Lock()
_REPORTS = {}
_FREE_LOOKUPS = {}
_SESSION_CACHE = {}
REPORT_ID_RE = re.compile(r'^[A-Za-z0-9_-]{16,64}$')
SESSION_ID_RE = re.compile(r'^cs_(?:live|test)_[A-Za-z0-9]{8,60}$')
PROOF_RE = re.compile(r'^[0-9a-f]{64}$')
_SESSION_PLACEHOLDER = '{CHECKOUT_SESSION_ID}'


class StripePermissionError(Exception):
    """The checkout key cannot read the session. No extra Stripe permission is requested."""


def paywall_enabled():
    return env_flag('PAYWALL_ENABLED', False)


def stripe_price_aud():
    raw = os.environ.get('STRIPE_PRICE_AUD', '500')
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return 500
    if value < 1:
        return 500
    return value


def free_lookup_daily_limit():
    raw = os.environ.get('FREE_LOOKUP_DAILY_LIMIT', '3')
    try:
        value = int(str(raw).strip())
    except (TypeError, ValueError):
        return 3
    if value < 1:
        return 3
    return min(value, 100000)


def clear_paywall_state():
    with _PAYWALL_LOCK:
        _REPORTS.clear()
        _FREE_LOOKUPS.clear()
        _SESSION_CACHE.clear()


def allow_free_lookup(ip):
    """Count a MotorWeb call against the free daily cap. Paywall off means no cap."""
    if not paywall_enabled():
        return True
    limit = free_lookup_daily_limit()
    day = time.strftime('%Y-%m-%d', time.gmtime())
    with _PAYWALL_LOCK:
        bucket = _FREE_LOOKUPS.setdefault(ip, {})
        for key in list(bucket):
            if key != day:
                del bucket[key]
        count = bucket.get(day, 0)
        if count >= limit:
            return False
        bucket[day] = count + 1
        return True


def issue_report(vehicles):
    report_id = secrets.token_urlsafe(18)
    summary = [{
        'make': item.get('make', ''),
        'model': item.get('model', ''),
        'year': item.get('year', ''),
        'variant': item.get('variant', ''),
        'body-style': item.get('body-style', ''),
    } for item in vehicles]
    with _PAYWALL_LOCK:
        _REPORTS[report_id] = {'paid': False, 'vehicles': summary}
    return report_id


def report_unlocked(report_id):
    if not report_id or not REPORT_ID_RE.fullmatch(report_id):
        return None
    with _PAYWALL_LOCK:
        report = _REPORTS.get(report_id)
        if report is None:
            return None
        return bool(report['paid'])


def _clean_session_id(session_id):
    session_id = str(session_id or '').strip()
    if SESSION_ID_RE.fullmatch(session_id):
        return session_id
    return ''


def mark_report_paid(report_id, session_id=''):
    """Mark a report this process already issued. Unknown ids stay unpaid."""
    if not report_id or not REPORT_ID_RE.fullmatch(str(report_id)):
        return False
    session_id = _clean_session_id(session_id)
    with _PAYWALL_LOCK:
        report = _REPORTS.get(report_id)
        if report is None:
            return False
        report['paid'] = True
        if session_id:
            report['session_id'] = session_id
        return True


def remember_verified_payment(report_id, session_id):
    """Remember a payment Stripe has confirmed, including after a restart."""
    session_id = _clean_session_id(session_id)
    if not report_id or not REPORT_ID_RE.fullmatch(str(report_id)) or not session_id:
        return False
    with _PAYWALL_LOCK:
        report = _REPORTS.setdefault(report_id, {'paid': False, 'vehicles': []})
        report['paid'] = True
        report['session_id'] = session_id
        return True


def note_checkout_session(report_id, session_id):
    session_id = _clean_session_id(session_id)
    if not session_id or not REPORT_ID_RE.fullmatch(str(report_id or '')):
        return False
    with _PAYWALL_LOCK:
        report = _REPORTS.get(report_id)
        if report is None:
            return False
        report['session_id'] = session_id
        return True


def issued_session(report_id, session_id):
    session_id = _clean_session_id(session_id)
    if not session_id:
        return False
    with _PAYWALL_LOCK:
        report = _REPORTS.get(report_id)
        return bool(report and report.get('session_id') == session_id)


def stored_session_id(report_id):
    with _PAYWALL_LOCK:
        report = _REPORTS.get(report_id) or {}
        return _clean_session_id(report.get('session_id'))


def unlock_proof(report_id, session_id):
    """HMAC of the report id and checkout session id.

    Keyed with STRIPE_WEBHOOK_SECRET so no new secret is required. The browser
    stores the hex digest and sends it back after a restart. Rotating the
    webhook secret invalidates saved proofs; the paid Checkout Session can
    still be read with the existing Checkout Sessions key (Write includes Read).
    """
    secret = (os.environ.get('STRIPE_WEBHOOK_SECRET') or '').strip()
    session_id = _clean_session_id(session_id)
    if not secret or not REPORT_ID_RE.fullmatch(str(report_id or '')) or not session_id:
        return ''
    signed = f'{report_id}.{session_id}'.encode()
    return hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()


def proof_matches(report_id, session_id, proof):
    expected = unlock_proof(report_id, session_id)
    given = str(proof or '').strip().lower()
    if not expected or not PROOF_RE.fullmatch(given):
        return False
    return hmac.compare_digest(expected, given)


def unlock_payload(report_id, unlocked):
    payload = {'reportId': report_id, 'unlocked': bool(unlocked)}
    if not unlocked:
        return payload
    proof = unlock_proof(report_id, stored_session_id(report_id))
    session_id = stored_session_id(report_id)
    if proof and session_id:
        payload['sessionId'] = session_id
        payload['proof'] = proof
    return payload


def expected_livemode():
    key = (os.environ.get('STRIPE_SECRET_KEY') or '').strip()
    if '_live_' in key:
        return True
    if '_test_' in key:
        return False
    return None


def session_pays_for_report(session, report_id):
    if not isinstance(session, dict) or not REPORT_ID_RE.fullmatch(str(report_id or '')):
        return False
    if session.get('payment_status') != 'paid' or session.get('status') != 'complete':
        return False
    if session.get('mode') != 'payment':
        return False
    if str(session.get('currency') or '').lower() != 'aud':
        return False
    livemode = expected_livemode()
    if livemode is not None and session.get('livemode') is not livemode:
        return False
    try:
        amount = int(session.get('amount_total'))
    except (TypeError, ValueError):
        return False
    if amount != stripe_price_aud():
        return False
    meta = session.get('metadata') if isinstance(session.get('metadata'), dict) else {}
    meta_id = str(meta.get('report_id') or '')
    ref_id = str(session.get('client_reference_id') or '')
    if meta_id and ref_id and meta_id != ref_id:
        return False
    return (meta_id or ref_id) == report_id


def stripe_retrieve_session(session_id):
    """Read a Checkout Session. Write permission on that resource includes Read."""
    session_id = _clean_session_id(session_id)
    secret = (os.environ.get('STRIPE_SECRET_KEY') or '').strip()
    if not session_id or not secret:
        return None
    now = time.monotonic()
    with _PAYWALL_LOCK:
        cached = _SESSION_CACHE.get(session_id)
        if cached and now - cached[0] < 60:
            return cached[1]
    request = urllib.request.Request(
        'https://api.stripe.com/v1/checkout/sessions/' + urllib.parse.quote(session_id),
        headers={'Authorization': f'Bearer {secret}'},
        method='GET',
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            session = json.loads(response.read(65536).decode())
    except urllib.error.HTTPError as exc:
        try:
            exc.read(65536)
        except Exception:
            pass
        exc.close()
        if exc.code in (401, 403):
            raise StripePermissionError()
        return None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, ValueError):
        return None
    if isinstance(session, dict) and session.get('payment_status') == 'paid':
        with _PAYWALL_LOCK:
            if len(_SESSION_CACHE) > 400:
                _SESSION_CACHE.clear()
            _SESSION_CACHE[session_id] = (now, session)
    return session if isinstance(session, dict) else None


def confirm_unlock(report_id, session_id, proof):
    """Return True, False, or None (unknown report, still unpaid)."""
    if not REPORT_ID_RE.fullmatch(str(report_id or '')):
        return None
    session_id = _clean_session_id(session_id)
    known = report_unlocked(report_id)
    if known is True:
        return True
    if session_id and proof_matches(report_id, session_id, proof):
        remember_verified_payment(report_id, session_id)
        return True
    if session_id and (os.environ.get('STRIPE_SECRET_KEY') or '').strip():
        try:
            retrieved = stripe_retrieve_session(session_id)
        except StripePermissionError:
            retrieved = None
        if session_pays_for_report(retrieved, report_id):
            remember_verified_payment(report_id, session_id)
            return True
    if known is None:
        return None
    return False


def with_checkout_session(url):
    """Put Stripe's session id on the success URL so a restart can re-check it."""
    parts = urllib.parse.urlsplit(url or '')
    if _SESSION_PLACEHOLDER in parts.query:
        return url
    pairs = [(key, value) for key, value in urllib.parse.parse_qsl(parts.query, keep_blank_values=True) if key != 'session_id']
    encoded = urllib.parse.urlencode(pairs)
    extra = 'session_id=' + _SESSION_PLACEHOLDER
    query = f'{encoded}&{extra}' if encoded else extra
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, query, parts.fragment))


def read_body(environ, limit=65536):
    try:
        length = int(environ.get('CONTENT_LENGTH') or 0)
    except (TypeError, ValueError):
        length = 0
    if length < 0 or length > limit:
        return None
    return environ['wsgi.input'].read(length)


def allowed_return_url(url):
    parsed = urllib.parse.urlparse(url or '')
    if parsed.scheme not in {'http', 'https'} or not parsed.netloc:
        return False
    origin = f'{parsed.scheme}://{parsed.netloc}'
    if origin in ALLOWED_ORIGINS:
        return True
    return parsed.hostname in {'localhost', '127.0.0.1'}


def verify_stripe_signature(payload, header, secret, tolerance=300):
    if not payload or not header or not secret:
        return False
    parts = {}
    for item in header.split(','):
        if '=' not in item:
            continue
        key, value = item.split('=', 1)
        parts.setdefault(key.strip(), []).append(value.strip())
    timestamps = parts.get('t') or []
    signatures = parts.get('v1') or []
    if not timestamps or not signatures:
        return False
    try:
        timestamp = int(timestamps[0])
    except ValueError:
        return False
    if abs(int(time.time()) - timestamp) > tolerance:
        return False
    signed = str(timestamp).encode() + b'.' + payload
    expected = hmac.new(secret.encode(), signed, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, signature) for signature in signatures)


def stripe_checkout(report_id, success_url, cancel_url):
    secret = (os.environ.get('STRIPE_SECRET_KEY') or '').strip()
    if not secret:
        return None
    amount = stripe_price_aud()
    form = urllib.parse.urlencode({
        'mode': 'payment',
        'success_url': with_checkout_session(success_url),
        'cancel_url': cancel_url,
        'client_reference_id': report_id,
        'metadata[report_id]': report_id,
        'line_items[0][quantity]': '1',
        'line_items[0][price_data][currency]': 'aud',
        'line_items[0][price_data][unit_amount]': str(amount),
        'line_items[0][price_data][product_data][name]': 'ShopTheBuild full build report',
    }).encode()
    request = urllib.request.Request(
        'https://api.stripe.com/v1/checkout/sessions',
        data=form,
        headers={'Authorization': f'Bearer {secret}', 'Content-Type': 'application/x-www-form-urlencoded'},
        method='POST',
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        data = json.loads(response.read().decode())
    if not data.get('url'):
        raise ValueError('stripe checkout missing url')
    return data


@lru_cache(maxsize=4)
def client_context(encoded, password):
    try:
        key, cert, chain = load_key_and_certificates(
            base64.b64decode(encoded, validate=True),
            password.encode(),
        )
    except Exception as exc:
        raise ValueError('invalid motorweb certificate') from exc
    if key is None or cert is None:
        raise ValueError('invalid motorweb certificate')
    context = ssl.create_default_context()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'identity.pem'
        path.write_bytes(key.private_bytes(
            serialization.Encoding.PEM,
            serialization.PrivateFormat.PKCS8,
            serialization.NoEncryption(),
        ) + b''.join(item.public_bytes(serialization.Encoding.PEM) for item in [cert, *(chain or [])]))
        context.load_cert_chain(str(path))
    return context


@lru_cache(maxsize=16)
def lookup(endpoint, query):
    return read_vehicles(endpoint,query,('make','model','year','variant','vehicle-description','body-style'))


def read_vehicles(endpoint,query,fields):
    pair = credentials()
    if pair is None:
        raise ValueError('invalid motorweb certificate')
    encoded, password = pair
    url = endpoint + '?' + urllib.parse.urlencode(query)
    with urllib.request.urlopen(url, context=client_context(encoded, password), timeout=12) as response:
        data = response.read(262145)
    if len(data) > 262144:
        raise ValueError('Oversized response')
    root = ET.fromstring(data)
    if root.tag != 'auto-description':
        raise ValueError('Unexpected response')
    return [{name: v.findtext(name, '') for name in fields}
        for v in root.findall('vehicle')]


def build_query(params):
    if plate_allowlist_enabled():
        if set(params) == {'vin'} and len(params['vin']) == 1 and params['vin'][0] in TEST_VEHICLES.values():
            return (('vin', params['vin'][0]),)
        if (set(params) == {'plate', 'jurisdiction'} and all(len(v) == 1 for v in params.values())
                and (params['jurisdiction'][0], params['plate'][0]) in TEST_VEHICLES):
            return (('plate', params['plate'][0]), ('jurisdiction', params['jurisdiction'][0]))
        return None
    if set(params) == {'vin'} and len(params['vin']) == 1:
        vin = params['vin'][0].strip().upper()
        if VIN_RE.fullmatch(vin):
            return (('vin', vin),)
        return None
    if set(params) == {'plate', 'jurisdiction'} and all(len(v) == 1 for v in params.values()):
        plate = re.sub(r'[\s-]+', '', params['plate'][0].strip().upper())
        jurisdiction = params['jurisdiction'][0].strip().upper()
        if PLATE_RE.fullmatch(plate) and jurisdiction in JURISDICTIONS:
            return (('plate', plate), ('jurisdiction', jurisdiction))
    return None


def build_vehicle(reg):
    from ai_build_policy import GUIDANCE_FIELDS, ai_guidance_mode
    guidance = ai_guidance_mode()
    confirmed = os.getenv('BUILD_PROVIDER_FIELDS_CONFIRMED') == 'true'
    if (not motorweb_active() or plate_allowlist_enabled()
            or motorweb_base_url() != 'https://robot.motorweb.com.au/b2b/autodescription/generate/xml/1.1'
            or reg.plate in {'PILOTGT','PILOTGTS'} or (reg.state,reg.plate) in TEST_VEHICLES
            or (not confirmed and not guidance)):
        return None
    fields = ('make','model','year','variant','body-style','engine-code','transmission-code','drivetrain','vin')
    rows = read_vehicles(motorweb_base_url(),(('plate',reg.plate),('jurisdiction',reg.state)),fields)
    if len(rows)==1 and rows[0].get('vin') not in TEST_VEHICLES.values():
        record = rows[0]
        if guidance and not all(str(record.get(name) or '').strip() for name in GUIDANCE_FIELDS):
            return None
        return record


build_store = build_app = None
if os.getenv('BUILD_ACCOUNTS_ENABLED')=='true':
    from build_service import configure
    build_store,build_app = configure(build_vehicle)

storage_probe = None
if os.environ.get('BUILD_DATABASE_URL'):
    from build_readiness import start
    storage_probe = start(os.environ['BUILD_DATABASE_URL'])


def application(environ, start_response):
    if build_app and environ.get('PATH_INFO') in {
            '/builds','/builds.js','/builds.css','/login','/logout','/callback','/api/builds'}:
        return build_app(environ,start_response)
    request_origin = environ.get('HTTP_ORIGIN', '')
    allow_origin = request_origin if request_origin in ALLOWED_ORIGINS else DEFAULT_ORIGIN
    headers = [
        ('Content-Type', 'application/json'),
        ('Cache-Control', 'no-store'),
        ('Access-Control-Allow-Origin', allow_origin),
        ('Vary', 'Origin'),
    ]

    def reply(status, value, extra=()):
        start_response(status, [*headers, *extra])
        return [json.dumps(value).encode()]

    path = environ.get('PATH_INFO') or '/'
    method = environ.get('REQUEST_METHOD') or 'GET'
    if path == '/health':
        state = 'active' if motorweb_active() else 'inactive'
        result = {'status': 'running', 'motorweb': state}
        if storage_probe is not None:
            result['build_database_ready_at_start'] = storage_probe['status']=='ready'
        return reply('200 OK', result)
    if path in {CHECKOUT_PATH, UNLOCK_PATH, merch.PATH, ebay_parts.PATH} and method == 'OPTIONS':
        return reply('204 No Content', {}, (
            ('Access-Control-Allow-Methods', 'GET, POST, OPTIONS'),
            ('Access-Control-Allow-Headers', 'Content-Type'),
            ('Access-Control-Max-Age', '600'),
        ))
    if path == CHECKOUT_PATH:
        if build_app or os.getenv('LEGACY_CHECKOUT_CLOSED')=='true':
            return reply('410 Gone', {'error':'New legacy purchases are closed. Existing purchases remain available.'})
        return create_checkout_response(environ, reply)
    if path == merch.PATH:
        return create_merch_checkout_response(environ, reply)
    if path == ebay_parts.PATH:
        return ebay_parts.handle(environ, reply, client_ip)
    if path == WEBHOOK_PATH:
        return stripe_webhook_response(environ, reply)
    if path == UNLOCK_PATH:
        return unlock_response(environ, reply)
    if path != LOOKUP_PATH:
        return reply('404 Not Found', {})
    if environ.get('REQUEST_METHOD') == 'GET' and not allow_lookup(client_ip(environ)):
        return reply(
            '429 Too Many Requests',
            {'error': 'Too many lookups. Try again in a minute.'},
            (('Retry-After', '60'),),
        )
    if not motorweb_active():
        return reply('503 Service Unavailable', {'error': 'lookup not yet enabled'})
    if environ.get('REQUEST_METHOD') != 'GET':
        return reply('405 Method Not Allowed', {})
    params = urllib.parse.parse_qs(environ.get('QUERY_STRING', ''))
    query = build_query(params)
    if query is None:
        if plate_allowlist_enabled():
            return reply('400 Bad Request', {'error': 'Use a MotorWeb test vehicle, such as QLD CB03.'})
        return reply('400 Bad Request', {'error': 'Provide a 17-character VIN, or a plate and Australian jurisdiction.'})
    if paywall_enabled() and not allow_free_lookup(client_ip(environ)):
        return reply(
            '429 Too Many Requests',
            {'error': 'Free lookup limit reached for today.'},
            (('Retry-After', '86400'),),
        )
    try:
        vehicles = lookup(motorweb_base_url(), query)
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code == 400:
            return reply('404 Not Found', {'error': 'MotorWeb could not match that test vehicle.'})
        return reply('502 Bad Gateway', {'error': 'MotorWeb could not complete the test lookup.'})
    except (OSError, ValueError, KeyError, ET.ParseError):
        return reply('503 Service Unavailable', {'error': 'The MotorWeb test connection is unavailable.'})
    payload = {'vehicles': vehicles}
    if paywall_enabled():
        payload['reportId'] = issue_report(vehicles)
    return reply('200 OK', payload)


def create_checkout_response(environ, reply):
    if not paywall_enabled():
        return reply('404 Not Found', {'error': 'paywall disabled'})
    if environ.get('REQUEST_METHOD') != 'POST':
        return reply('405 Method Not Allowed', {})
    raw = read_body(environ)
    if raw is None:
        return reply('400 Bad Request', {'error': 'Invalid request body.'})
    try:
        body = json.loads(raw.decode() or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return reply('400 Bad Request', {'error': 'Invalid request body.'})
    report_id = str(body.get('reportId') or '').strip()
    confirmed = confirm_unlock(report_id, body.get('sessionId') or body.get('session_id'), body.get('proof'))
    if confirmed is True:
        return reply('200 OK', unlock_payload(report_id, True))
    if confirmed is None:
        return reply('404 Not Found', {'error': 'Unknown report.'})
    success_url = str(body.get('successUrl') or '')
    cancel_url = str(body.get('cancelUrl') or '')
    if not allowed_return_url(success_url) or not allowed_return_url(cancel_url):
        return reply('400 Bad Request', {'error': 'Return URL is not allowed.'})
    if not (os.environ.get('STRIPE_SECRET_KEY') or '').strip():
        return reply('503 Service Unavailable', {'error': 'stripe not configured'})
    try:
        session = stripe_checkout(report_id, success_url, cancel_url)
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return reply('502 Bad Gateway', {'error': 'Stripe could not start checkout.'})
    note_checkout_session(report_id, session.get('id', ''))
    return reply('200 OK', {'reportId': report_id, 'sessionId': session.get('id', ''), 'url': session['url']})


def stripe_webhook_response(environ, reply):
    if environ.get('REQUEST_METHOD') != 'POST':
        return reply('405 Method Not Allowed', {})
    secret = (os.environ.get('STRIPE_WEBHOOK_SECRET') or '').strip()
    if not secret:
        return reply('503 Service Unavailable', {'error': 'stripe webhook not configured'})
    raw = read_body(environ)
    if raw is None:
        return reply('400 Bad Request', {'error': 'Invalid webhook body.'})
    header = environ.get('HTTP_STRIPE_SIGNATURE', '')
    if not verify_stripe_signature(raw, header, secret):
        return reply('400 Bad Request', {'error': 'Invalid Stripe signature.'})
    try:
        event = json.loads(raw.decode())
    except (UnicodeDecodeError, json.JSONDecodeError):
        return reply('400 Bad Request', {'error': 'Invalid webhook body.'})
    if build_store:
        try:
            if build_store.webhook(event):
                return reply('200 OK', {'received':True})
        except Exception:
            return reply('503 Service Unavailable', {'error':'Retry payment reconciliation.'})
    event_type = event.get('type')
    session = (event.get('data') or {}).get('object') or {}
    if event_type in {'checkout.session.completed', 'checkout.session.async_payment_succeeded'}:
        merch_reply = fulfil_merch_checkout(event_type, session, reply)
        if merch_reply is not None:
            return merch_reply
    if event_type == 'checkout.session.completed':
        record_checkout_completed(session)
    return reply('200 OK', {'received': True})


def fulfil_merch_checkout(event_type, session, reply):
    """Handle paid merch Checkout events. Return a WSGI reply, or None to continue."""
    if not isinstance(session, dict):
        return None
    meta = session.get('metadata') if isinstance(session.get('metadata'), dict) else {}
    if str(meta.get('kind') or '') != 'merch':
        return None
    if event_type == 'checkout.session.completed' and session.get('payment_status') != 'paid':
        return reply('200 OK', {'received': True})
    if event_type == 'checkout.session.async_payment_succeeded' and session.get('payment_status') not in {None, 'paid'}:
        return reply('200 OK', {'received': True})
    try:
        merch.fulfil_paid_session(session)
    except merch.PrintfulConfigError:
        return reply('500 Internal Server Error', {'error': 'printful not configured'})
    except (merch.PrintfulError, ValueError, TypeError, KeyError):
        return reply('500 Internal Server Error', {'error': 'printful fulfilment failed'})
    return reply('200 OK', {'received': True})


def record_checkout_completed(session):
    """Unlock only a paid session. A fake or unpaid event leaves every report locked."""
    if not isinstance(session, dict) or session.get('payment_status') != 'paid':
        return False
    meta = session.get('metadata') if isinstance(session.get('metadata'), dict) else {}
    if str(meta.get('kind') or '') == 'merch':
        return False
    report_id = str(meta.get('report_id') or session.get('client_reference_id') or '').strip()
    session_id = _clean_session_id(session.get('id'))
    if not REPORT_ID_RE.fullmatch(report_id):
        return False
    if not session_id:
        return mark_report_paid(report_id)
    try:
        retrieved = stripe_retrieve_session(session_id)
    except StripePermissionError:
        if issued_session(report_id, session_id):
            return mark_report_paid(report_id, session_id)
        return False
    if session_pays_for_report(retrieved, report_id):
        return remember_verified_payment(report_id, session_id)
    return False


def create_merch_checkout_response(environ, reply):
    if not merch.merch_enabled():
        return reply('404 Not Found', {'error': 'merch disabled'})
    if environ.get('REQUEST_METHOD') != 'POST':
        return reply('405 Method Not Allowed', {})
    raw = read_body(environ)
    if raw is None:
        return reply('400 Bad Request', {'error': 'Invalid request body.'})
    try:
        body = json.loads(raw.decode() or '{}')
    except (UnicodeDecodeError, json.JSONDecodeError):
        return reply('400 Bad Request', {'error': 'Invalid request body.'})
    if not isinstance(body, dict):
        return reply('400 Bad Request', {'error': 'Invalid request body.'})
    try:
        lines = merch.normalise_items(body.get('items'))
    except ValueError as exc:
        return reply('400 Bad Request', {'error': str(exc)})
    success_url = str(body.get('successUrl') or '')
    cancel_url = str(body.get('cancelUrl') or '')
    if not allowed_return_url(success_url) or not allowed_return_url(cancel_url):
        return reply('400 Bad Request', {'error': 'Return URL is not allowed.'})
    if not (os.environ.get('STRIPE_SECRET_KEY') or '').strip():
        return reply('503 Service Unavailable', {'error': 'stripe not configured'})
    try:
        session = merch.create_session(lines, success_url, cancel_url)
    except (OSError, ValueError, KeyError, json.JSONDecodeError):
        return reply('502 Bad Gateway', {'error': 'Stripe could not start checkout.'})
    return reply('200 OK', {'sessionId': session.get('id', ''), 'url': session['url']})


def unlock_response(environ, reply):
    if not paywall_enabled():
        return reply('404 Not Found', {'error': 'paywall disabled'})
    if environ.get('REQUEST_METHOD') != 'GET':
        return reply('405 Method Not Allowed', {})
    params = urllib.parse.parse_qs(environ.get('QUERY_STRING', ''))
    report_id = (params.get('reportId') or [''])[0].strip()
    session_id = (params.get('sessionId') or params.get('session_id') or [''])[0]
    proof = (params.get('proof') or [''])[0]
    unlocked = confirm_unlock(report_id, session_id, proof)
    if unlocked is None:
        return reply('404 Not Found', {'error': 'Unknown report.'})
    return reply('200 OK', unlock_payload(report_id, unlocked))
