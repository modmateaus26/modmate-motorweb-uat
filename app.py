"""WSGI service for the ModMate MotorWeb lookup.

UAT behaviour is the default: the MotorWeb UAT base URL, the test-plate
allowlist, and the existing MOTORWEB_UAT_P12_BASE64 / MOTORWEB_UAT_PASSWORD
certificate variables. Production overrides those with environment variables
and can boot before a certificate is installed.
"""
import base64
import json
import os
import re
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

ALLOWED_ORIGINS = {
    'https://modmate-australia.jaymonengineering.chatgpt.site',
    'https://shopthebuild-frontend.onrender.com',
    'https://shopthebuild.online',
    'https://www.shopthebuild.online',
    'https://shopthebuild.com.au',
    'https://www.shopthebuild.com.au',
}
DEFAULT_ORIGIN = 'https://modmate-australia.jaymonengineering.chatgpt.site'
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
    return [{name: v.findtext(name, '') for name in
        ('make', 'model', 'year', 'variant', 'vehicle-description', 'body-style')}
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


def application(environ, start_response):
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
    if path == '/health':
        state = 'active' if motorweb_active() else 'inactive'
        return reply('200 OK', {'status': 'running', 'motorweb': state})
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
    try:
        vehicles = lookup(motorweb_base_url(), query)
    except urllib.error.HTTPError as exc:
        exc.close()
        if exc.code == 400:
            return reply('404 Not Found', {'error': 'MotorWeb could not match that test vehicle.'})
        return reply('502 Bad Gateway', {'error': 'MotorWeb could not complete the test lookup.'})
    except (OSError, ValueError, KeyError, ET.ParseError):
        return reply('503 Service Unavailable', {'error': 'The MotorWeb test connection is unavailable.'})
    return reply('200 OK', {'vehicles': vehicles})
