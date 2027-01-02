"""Second-hand listings funded by a verified unlimited build purchase."""
import base64
import binascii
from contextlib import closing
from decimal import Decimal
from http.cookies import CookieError, SimpleCookie
from io import BytesIO
import json
import os
from pathlib import Path
import re
import time
from urllib.parse import parse_qs
from uuid import uuid4

from PIL import Image, ImageOps

from build_database import connect


ROOT = '/marketplace'
API = '/api/marketplace'
PHOTO_ROOT = API + '/photo/'
FILES = {
    ROOT: ('marketplace.html', 'text/html; charset=utf-8'),
    ROOT + '.css': ('marketplace.css', 'text/css; charset=utf-8'),
    ROOT + '.js': ('marketplace.js', 'text/javascript; charset=utf-8'),
}
STATES = {'ACT', 'NSW', 'NT', 'QLD', 'SA', 'TAS', 'VIC', 'WA'}
CONDITIONS = {'Used', 'Reconditioned', 'For parts'}
LISTING_FIELDS = (
    'id', 'title', 'price_cents', 'condition', 'fitment', 'suburb', 'state',
    'description', 'contact_type', 'contact', 'status', 'photos',
)
LISTING_COLUMNS = ', '.join('l.' + field for field in LISTING_FIELDS[:-1])
ELIGIBLE_ORDER = """
    SELECT 1 FROM commercial_orders
    WHERE owner=? AND offer='unlimited' AND phase='paid'
      AND payment IS NOT NULL AND payment<>''
"""
ID = re.compile(r'[a-f0-9]{32}')
EMAIL = re.compile(r'[A-Za-z0-9.!$&*+_~%-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+')
PRICE = re.compile(r'\d{1,7}(?:\.\d{1,2})?')
BODY_LIMIT = 2_000_000


def handles(path):
    return path in FILES or path == API or path.startswith(PHOTO_ROOT)


def required_text(data, key, maximum):
    value = data.get(key)
    if not isinstance(value, str) or not (value := value.strip()) or len(value) > maximum:
        raise ValueError(f'Check {key.replace("_", " ")}.')
    return value


def listing_details(data):
    price = required_text(data, 'price', 10)
    if not PRICE.fullmatch(price):
        raise ValueError('Enter an asking price in Australian dollars.')
    condition = required_text(data, 'condition', 20)
    state = required_text(data, 'state', 3)
    if condition not in CONDITIONS or state not in STATES:
        raise ValueError('Choose a condition and state.')
    kind = data.get('contact_type')
    value = required_text(data, 'contact', 150)
    if kind == 'phone':
        value = re.sub(r'[ ()-]', '', value)
        if not re.fullmatch(r'(?:0[23478]\d{8}|\+61[23478]\d{8})', value):
            raise ValueError('Enter an Australian phone number.')
    elif kind != 'email' or not EMAIL.fullmatch(value):
        raise ValueError('Enter an email address or Australian phone number.')
    if data.get('share_contact') is not True:
        raise ValueError('Confirm that buyers can see the contact details you supplied.')
    return (
        required_text(data, 'title', 100), int(Decimal(price) * 100), condition,
        required_text(data, 'fitment', 150), required_text(data, 'suburb', 60), state,
        required_text(data, 'description', 2000), kind, value,
    )


def listing_photos(values):
    if not isinstance(values, list) or not 1 <= len(values) <= 3:
        raise ValueError('Add one to three photos.')
    photos = []
    for value in values:
        try:
            if not isinstance(value, str) or len(value) > 600_000:
                raise ValueError()
            raw = base64.b64decode(value, validate=True)
            with Image.open(BytesIO(raw), formats=['JPEG', 'PNG', 'WEBP']) as image:
                if image.width * image.height > 12_000_000:
                    raise ValueError()
                image.draft('RGB', (1400, 1400))
                photo = ImageOps.exif_transpose(image).convert('RGB')
                photo.thumbnail((1200, 1200))
                encoded = BytesIO()
                photo.save(encoded, format='JPEG', quality=82)
                photos.append(base64.b64encode(encoded.getvalue()).decode('ascii'))
        except (ValueError, OSError, binascii.Error, Image.DecompressionBombError) as exc:
            raise ValueError('Use JPEG, PNG or WebP photos up to 450 KB each.') from exc
    return photos


class Listings:
    def __init__(self, path):
        self.path = path
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS marketplace_listings (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, title TEXT NOT NULL,
                price_cents INTEGER NOT NULL, condition TEXT NOT NULL, fitment TEXT NOT NULL,
                suburb TEXT NOT NULL, state TEXT NOT NULL, description TEXT NOT NULL,
                contact_type TEXT NOT NULL, contact TEXT NOT NULL, status TEXT NOT NULL,
                created INTEGER NOT NULL, photo_count INTEGER NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS marketplace_photos (
                listing_id TEXT NOT NULL REFERENCES marketplace_listings(id),
                position INTEGER NOT NULL, jpeg TEXT NOT NULL, PRIMARY KEY (listing_id, position)
            )""")
            db.execute("""CREATE INDEX IF NOT EXISTS marketplace_feed
                        ON marketplace_listings(status, created, id)""")
            db.execute("""CREATE INDEX IF NOT EXISTS marketplace_owner
                        ON marketplace_listings(owner, created, id)""")

    def can_sell(self, owner):
        if not owner:
            return False
        with closing(connect(self.path)) as db:
            return db.execute(ELIGIBLE_ORDER, (owner,)).fetchone() is not None

    def add(self, owner, data):
        details = listing_details(data)
        photos = listing_photos(data.get('photos'))
        listing_id = uuid4().hex
        with closing(connect(self.path)) as db, db:
            created = db.execute(f"""INSERT INTO marketplace_listings
                (id, owner, title, price_cents, condition, fitment, suburb, state, description,
                 contact_type, contact, status, created, photo_count)
                SELECT ?,?,?,?,?,?,?,?,?,?,?,'pending',?,? WHERE EXISTS ({ELIGIBLE_ORDER})
            """, (listing_id, owner, *details, int(time.time()), len(photos), owner))
            if not created.rowcount:
                raise PermissionError('A paid A$5 Unlimited Build purchase is required to list parts.')
            for position, photo in enumerate(photos):
                db.execute('INSERT INTO marketplace_photos VALUES (?,?,?)', (listing_id, position, photo))
        return listing_id

    def browse(self, state, query, page):
        conditions = ["l.status='published'"]
        values = []
        if state:
            conditions.append('l.state=?')
            values.append(state)
        if query:
            term = '%' + query.lower().replace('!', '!!').replace('%', '!%').replace('_', '!_') + '%'
            conditions.append("(lower(l.title) LIKE ? ESCAPE '!' OR lower(l.fitment) LIKE ? ESCAPE '!')")
            values.extend((term, term))
        with closing(connect(self.path)) as db:
            rows = db.execute(f"""SELECT {LISTING_COLUMNS},l.photo_count FROM marketplace_listings l
                WHERE {' AND '.join(conditions)}
                ORDER BY l.created DESC, l.id DESC LIMIT 25 OFFSET ?""", (*values, page * 24)).fetchall()
        results = [dict(zip(LISTING_FIELDS, row)) for row in rows[:24]]
        for item in results:
            item.pop('contact')
        return {'listings': results, 'more': len(rows) > 24}

    def mine(self, owner, review=False):
        if not owner:
            return []
        restriction = "l.status='pending'" if review else 'l.owner=?'
        with closing(connect(self.path)) as db:
            rows = db.execute(f"""SELECT {LISTING_COLUMNS},l.photo_count FROM marketplace_listings l
                WHERE {restriction} AND l.status<>'removed'
                ORDER BY l.created DESC,l.id DESC LIMIT 100""", () if review else (owner,)).fetchall()
        return [dict(zip(LISTING_FIELDS, row)) for row in rows]

    def contact(self, listing_id):
        with closing(connect(self.path)) as db:
            row = db.execute("""SELECT contact_type,contact FROM marketplace_listings
                              WHERE id=? AND status='published'""", (listing_id,)).fetchone()
        return dict(zip(('contact_type', 'contact'), row)) if row else None

    def photo(self, listing_id, position, owner, review):
        with closing(connect(self.path)) as db:
            row = db.execute("""SELECT p.jpeg FROM marketplace_photos p
                JOIN marketplace_listings l ON p.listing_id=l.id
                WHERE l.id=? AND p.position=? AND l.status<>'removed'
                AND (l.status='published' OR l.owner=? OR (? AND l.status='pending'))
            """, (listing_id, position, owner or '', review)).fetchone()
        return base64.b64decode(row[0]) if row else None

    def update_status(self, listing_id, owner, action, review):
        changes = {
            'sold': ('sold', "owner=? AND status='published'", (owner,)),
            'remove': ('removed', "owner=? AND status IN ('pending','published','sold','rejected')", (owner,)),
            'approve': ('published', "status='pending'", ()),
            'reject': ('rejected', "status='pending'", ()),
        }
        if action not in changes:
            raise ValueError('Choose a listing action.')
        if action in ('approve', 'reject') and not review:
            raise PermissionError('Moderator access required.')
        status, condition, args = changes[action]
        with closing(connect(self.path)) as db, db:
            updated = db.execute(f'UPDATE marketplace_listings SET status=? WHERE id=? AND {condition}',
                                 (status, listing_id, *args))
            if not updated.rowcount:
                raise LookupError()
            if status == 'removed':
                db.execute('DELETE FROM marketplace_photos WHERE listing_id=?', (listing_id,))
                db.execute("""UPDATE marketplace_listings SET contact='',description=''
                              WHERE id=?""", (listing_id,))


class Marketplace:
    def __init__(self, path, sessions, origin):
        self.listings = Listings(path)
        self.sessions = sessions
        self.origin = origin
        self.moderators = set(os.getenv('MARKETPLACE_MODERATOR_ACCOUNTS', '').split())

    def account(self, env):
        try:
            token = SimpleCookie(env.get('HTTP_COOKIE', '')).get('__Host-stb_session')
        except CookieError:
            return None
        return self.sessions.account(token.value) if token else None

    def __call__(self, env, start_response):
        def reply(status, body, content_type='application/json'):
            start_response(status, [
                ('Content-Type', content_type), ('Cache-Control', 'no-store'),
                ('X-Content-Type-Options', 'nosniff'), ('Referrer-Policy', 'same-origin'),
                ('Content-Security-Policy', "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'; img-src 'self' blob:"),
            ])
            return [body if isinstance(body, bytes) else json.dumps(body).encode()]

        path, method = env.get('PATH_INFO', ''), env.get('REQUEST_METHOD', '')
        try:
            if path in FILES and method == 'GET':
                name, mime = FILES[path]
                return reply('200 OK', Path(__file__).with_name(name).read_bytes(), mime)
            owner = self.account(env)
            review = bool(owner and owner in self.moderators)
            if path.startswith(PHOTO_ROOT) and method == 'GET':
                parts = path.removeprefix(PHOTO_ROOT).split('/')
                if len(parts) != 2 or not ID.fullmatch(parts[0]) or parts[1] not in ('0', '1', '2'):
                    raise LookupError()
                photo = self.listings.photo(parts[0], int(parts[1]), owner, review)
                if photo is None:
                    raise LookupError()
                return reply('200 OK', photo, 'image/jpeg')
            if path != API:
                raise LookupError()
            if method == 'GET':
                params = parse_qs(env.get('QUERY_STRING', '')[:1024])
                listing_id = params.get('contact', [''])[0]
                if listing_id:
                    contact = self.listings.contact(listing_id) if ID.fullmatch(listing_id) else None
                    if not contact:
                        raise LookupError()
                    return reply('200 OK', contact)
                state = params.get('state', [''])[0]
                if state and state not in STATES:
                    raise ValueError('Choose a state.')
                page = min(max(int(params.get('page', [0])[0]), 0), 100)
                query = params.get('q', [''])[0].strip()[:120]
                result = self.listings.browse(state, query, page)
                result.update(signed_in=bool(owner), can_sell=self.listings.can_sell(owner),
                              mine=self.listings.mine(owner))
                if review:
                    result['review'] = self.listings.mine(owner, review=True)
                return reply('200 OK', result)
            if method != 'POST':
                return reply('405 Method Not Allowed', {'error': 'Unsupported method.'})
            if not owner:
                return reply('401 Unauthorized', {'error': 'Sign in first.'})
            if env.get('HTTP_ORIGIN') != self.origin:
                raise PermissionError('Open the marketplace from ShopTheBuild.')
            length = int(env.get('CONTENT_LENGTH') or 0)
            if not 0 < length <= BODY_LIMIT or env.get('CONTENT_TYPE', '').split(';')[0] != 'application/json':
                raise ValueError('Check the listing details and photo sizes.')
            data = json.loads(env['wsgi.input'].read(length))
            if not isinstance(data, dict):
                raise ValueError('Check the listing details.')
            if data.get('action') == 'list':
                listing_id = self.listings.add(owner, data)
                return reply('201 Created', {'id': listing_id, 'status': 'pending'})
            listing_id = str(data.get('id') or '')
            if not ID.fullmatch(listing_id):
                raise LookupError()
            self.listings.update_status(listing_id, owner, data.get('action'), review)
            return reply('200 OK', {'updated': True})
        except PermissionError as exc:
            return reply('403 Forbidden', {'error': str(exc)})
        except LookupError:
            return reply('404 Not Found', {'error': 'Listing unavailable.'})
        except (ValueError, TypeError) as exc:
            return reply('400 Bad Request', {'error': str(exc) or 'Check the listing details.'})
