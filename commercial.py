"""One-off production purchases. Never create orders from a Stripe callback."""
import hashlib
import json
import os
import re
import sys
import threading
import time
import uuid
from contextlib import closing
from urllib.parse import quote, urlsplit

import requests

from build_database import connect
from engine_evidence import corroborated_engine
from verified_parts_catalogue import verified_parts
from ai_build_policy import BUILD_MODES

ORIGIN = 'https://api.shopthebuild.com.au'
OFFERS = {
    'single': (110, 'price_1Upnwm3nVpsGbVT5zs3j4AHs'),
    'unlimited': (500, 'price_1Upnwp3nVpsGbVT5hsjRsURj'),
}
PURPOSE = 'stb_au_build_v1'
LOG_PREFIX = 'shopthebuild_checkout_failure'
# Stripe idempotency keys last 24 hours. Stay inside that window before treating a
# missing local session id as safe to recreate without a provider lookup.
IDEMPOTENCY_WINDOW = 82800
SESSION_ID = re.compile(r'cs_live_[a-zA-Z0-9]+')
ORDER_ID = re.compile(r'[0-9a-f]{32}')
_KEY_RE = re.compile(
    r'(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9*_=-]+|whsec_[A-Za-z0-9_]+|'
    r'(?:sk|rk|pk)_(?:live|test)_+|Bearer\s+\S+',
    re.I)
_EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
_VIN_RE = re.compile(r'\b[A-HJ-NPR-Z0-9]{17}\b')
_TOKEN_RE = re.compile(
    r'(?:__Host-stb_session|cookie|token|authorization)[=:\s]+\S+', re.I)
_CHECKOUT_LOCKS = {}
_CHECKOUT_GUARD = threading.Lock()


def stripe_secret():
    return (os.environ.get('STRIPE_SECRET_KEY') or '').strip()


def sanitise_log_text(value):
    text = ' '.join(str(value or '').split())
    text = _KEY_RE.sub('[redacted]', text)
    text = _EMAIL_RE.sub('[redacted]', text)
    text = _VIN_RE.sub('[redacted]', text)
    text = _TOKEN_RE.sub('[redacted]', text)
    return text[:240]


def log_failure(exc):
    """Write a host-visible failure line. Never include secrets or request bodies."""
    parts = [LOG_PREFIX, 'class=' + type(exc).__name__]
    status = getattr(exc, 'status', None)
    if status is not None:
        parts.append('status=' + sanitise_log_text(status))
        parts.append('type=' + sanitise_log_text(getattr(exc, 'error_type', '') or '-'))
        parts.append('code=' + sanitise_log_text(getattr(exc, 'code', '') or '-'))
        parts.append('param=' + sanitise_log_text(getattr(exc, 'param', '') or '-'))
        parts.append('request_id=' + sanitise_log_text(getattr(exc, 'request_id', '') or '-'))
        parts.append('message=' + sanitise_log_text(getattr(exc, 'safe_message', '') or str(exc)))
    elif isinstance(exc, requests.HTTPError) and getattr(exc, 'response', None) is not None:
        parts.append('status=' + sanitise_log_text(exc.response.status_code))
        parts.append('request_id=' + sanitise_log_text(
            exc.response.headers.get('Request-Id') or exc.response.headers.get('request-id') or '-'))
    print(' '.join(parts), file=sys.stderr, flush=True)


def checkout_lock(scope):
    with _CHECKOUT_GUARD:
        lock = _CHECKOUT_LOCKS.get(scope)
        if lock is None:
            lock = threading.Lock()
            _CHECKOUT_LOCKS[scope] = lock
        return lock


class StripeAPIError(Exception):
    def __init__(self, status, error_type='', code='', param='', request_id='', message=''):
        self.status = status
        self.error_type = error_type or ''
        self.code = code or ''
        self.param = param or ''
        self.request_id = request_id or ''
        self.safe_message = sanitise_log_text(message)
        super().__init__('Stripe request failed')


def eligible(record, sheets, catalogue, state, mode, budget):
    """All records must come from reviewed private sources, never the request body."""
    if mode not in BUILD_MODES or type(budget) is not int or budget <= 0:
        raise ValueError()
    engine = corroborated_engine(record.get('vin'), record, sheets)
    if not engine or record.get('variant','').strip().upper() in ('UNKNOWN','TBC','N/A'):
        raise PermissionError()
    identity = dict(make=record['make'], model=record['model'], year=int(record['year']),
                    engine=engine, body=record['body-style'], variant=record['variant'],
                    transmission=record['transmission-code'], drivetrain=record['drivetrain'])
    parts = []
    for part in verified_parts(identity, catalogue):
        if (part['price_cents'] <= budget and part.get('fitment_conditions') == []
                and part['identity'].get('drivetrain') == identity['drivetrain']
                and part['identity'].get('transmission') == identity['transmission']
                and part.get('independently_approved') is True
                and part.get('stock_verified') is True
                and isinstance(part.get('approved_modes'), list) and mode in part['approved_modes']
                and isinstance(part.get('approved_states'), list) and state in part['approved_states']
                and isinstance(part.get('road_evidence'), str) and part['road_evidence'].strip()
                and type(part.get('review_until')) is int and part['review_until'] > time.time()):
            parts.append(part)
    if not parts:
        raise PermissionError()
    return identity, parts


class Stripe:
    def request(self, route, form=None, key=None):
        secret = stripe_secret()
        if not secret.startswith(('sk_live_', 'rk_live_')):
            raise RuntimeError('Production Stripe configuration required')
        headers = {'Authorization': 'Bearer ' + secret}
        if key:
            headers['Idempotency-Key'] = key
        response = requests.request('POST' if form is not None else 'GET',
            'https://api.stripe.com/v1/' + route, headers=headers, data=form,
            timeout=8, allow_redirects=False)
        request_id = response.headers.get('Request-Id') or response.headers.get('request-id') or ''
        if response.status_code >= 400:
            error_type = code = param = message = ''
            try:
                payload = response.json()
                err = payload.get('error') if isinstance(payload, dict) else None
                if isinstance(err, dict):
                    error_type = err.get('type') or ''
                    code = err.get('code') or ''
                    param = err.get('param') or ''
                    message = err.get('message') or ''
                    request_id = err.get('request_id') or request_id
            except ValueError:
                message = ''
            raise StripeAPIError(response.status_code, error_type, code, param, request_id, message)
        return response.json()

    def create(self, oid, offer):
        return self.request('checkout/sessions', {
            'mode': 'payment', 'payment_method_types[0]': 'card',
            'line_items[0][price]': OFFERS[offer][1], 'line_items[0][quantity]': 1,
            'metadata[purpose]': PURPOSE, 'metadata[order]': oid,
            'client_reference_id': oid, 'success_url': ORIGIN+'/builds?return=1',
            'cancel_url': ORIGIN+'/builds?cancel=1',
        }, PURCHASE_KEY + oid)

    def retrieve(self, sid):
        if not SESSION_ID.fullmatch(sid or ''):
            raise ValueError()
        return self.request('checkout/sessions/'+sid+'?expand[]=line_items')

    def expire(self, sid):
        if not SESSION_ID.fullmatch(sid or ''):
            raise ValueError()
        return self.request('checkout/sessions/'+sid+'/expire', {})

    def sessions_for_order(self, oid, created):
        if not ORDER_ID.fullmatch(oid or ''):
            raise ValueError()
        found = []
        starting_after = None
        gte = max(0, int(created) - 120)
        for _ in range(10):
            route = 'checkout/sessions?limit=100&created[gte]=%d' % gte
            if starting_after:
                route += '&starting_after=' + quote(starting_after, safe='')
            page = self.request(route)
            rows = page.get('data') if isinstance(page, dict) else None
            if not isinstance(rows, list):
                raise RuntimeError('Stripe session list was incomplete')
            for session in rows:
                if not isinstance(session, dict):
                    continue
                meta = session.get('metadata') if isinstance(session.get('metadata'), dict) else {}
                if session.get('client_reference_id') == oid or meta.get('order') == oid:
                    found.append(session)
            if not page.get('has_more'):
                return found
            if not rows or not rows[-1].get('id'):
                raise RuntimeError('Stripe session list was incomplete')
            starting_after = rows[-1]['id']
        raise RuntimeError('Stripe session list was incomplete')


PURCHASE_KEY = 'build-once-'


class Ledger:
    def __init__(self, path, provider):
        self.path, self.provider = path, provider
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS commercial_orders (
                id TEXT PRIMARY KEY, owner TEXT NOT NULL, state TEXT NOT NULL, plate TEXT NOT NULL,
                vehicle TEXT NOT NULL, offer TEXT NOT NULL, created BIGINT NOT NULL,
                sid TEXT UNIQUE, payment TEXT UNIQUE, phase TEXT NOT NULL)""")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS commercial_open
                ON commercial_orders(owner,state,plate) WHERE phase IN ('pending','paid')""")
            db.execute("""CREATE TABLE IF NOT EXISTS commercial_reports (
                id TEXT PRIMARY KEY, oid TEXT NOT NULL REFERENCES commercial_orders(id),
                body TEXT NOT NULL, created BIGINT NOT NULL)""")

    def reconcile(self, oid, owner=None):
        with closing(connect(self.path)) as db:
            row = db.execute('SELECT owner,offer,sid,phase,created FROM commercial_orders WHERE id=?',
                             (oid,)).fetchone()
        if not row or (owner is not None and row[0] != owner):
            raise PermissionError()
        account, offer, sid, phase, created = row
        if phase != 'pending':
            return phase
        if not sid:
            sid = self._attach_listed_session(oid, offer, created)
        if not sid:
            raise RuntimeError('Checkout still being prepared')
        s = self.provider.retrieve(sid)
        cents, price_id = OFFERS[offer]
        if (s['id'] != sid or s['livemode'] is not True or s['mode'] != 'payment'
                or s.get('subscription') or s['client_reference_id'] != oid
                or s['metadata'].get('order') != oid or s['metadata'].get('purpose') != PURPOSE
                or s['currency'] != 'aud' or s['amount_total'] != cents):
            raise PermissionError()
        payment = None
        if s['status'] == 'expired' and s['payment_status'] == 'unpaid':
            phase = 'expired'
        elif s['status'] == 'complete' and s['payment_status'] == 'paid':
            items = s['line_items']
            if items['has_more'] or len(items['data']) != 1:
                raise PermissionError()
            line = items['data'][0]
            price = line['price']
            payment = s['payment_intent']
            if (line['quantity'] != 1 or price['id'] != price_id or price['type'] != 'one_time'
                    or price['livemode'] is not True or price['currency'] != 'aud'
                    or price['unit_amount'] != cents or not re.fullmatch('pi_[A-Za-z0-9]+',payment)):
                raise PermissionError()
            phase = 'paid'
        else:
            return 'pending'
        with closing(connect(self.path)) as db, db:
            db.execute("""UPDATE commercial_orders SET phase=?,payment=?
                          WHERE id=? AND owner=? AND phase='pending'""",(phase,payment,oid,account))
            return db.execute('SELECT phase FROM commercial_orders WHERE id=?',(oid,)).fetchone()[0]

    def checkout(self, owner, v, offer):
        if not owner or offer not in OFFERS or not v.vin:
            raise ValueError()
        vehicle = hashlib.sha256(v.vin.encode()).hexdigest()
        scope = (owner,v.state,v.plate)
        with checkout_lock(scope):
            return self._checkout_locked(owner, v, offer, vehicle, scope)

    def _checkout_locked(self, owner, v, offer, vehicle, scope):
        with closing(connect(self.path)) as db, db:
            inserted = db.execute("""INSERT INTO commercial_orders(id,owner,state,plate,vehicle,offer,created,phase)
                VALUES (?,?,?,?,?,?,?,'pending') ON CONFLICT DO NOTHING""",
                (uuid.uuid4().hex,*scope,vehicle,offer,int(time.time()))).rowcount == 1
            oid,vin,original,created,sid,phase = db.execute("""SELECT id,vehicle,offer,created,sid,phase
                FROM commercial_orders WHERE owner=? AND state=? AND plate=?
                AND phase IN ('paid','pending')""",scope).fetchone()
        if vin != vehicle:
            raise PermissionError()
        if phase == 'paid':
            return dict(phase=phase,offer=original)
        if phase != 'pending':
            return dict(phase=phase,offer=original)
        if not sid:
            sid = self._recover_missing_session(oid, original, created, inserted)
        if sid:
            phase = self.reconcile(oid, owner)
            if phase == 'paid':
                return dict(phase='paid',offer=original)
            if phase == 'expired':
                return self._checkout_locked(owner, v, offer, vehicle, scope)
            if phase != 'pending':
                return dict(phase=phase,offer=original)
            session = self.provider.retrieve(sid)
            if original != offer:
                released = self._release_unpaid_session(oid, owner, sid, session)
                if not released:
                    return dict(phase='paid', offer=original)
                return self._checkout_locked(owner, v, offer, vehicle, scope)
            return self._checkout_url(oid, original, session)
        if original != offer:
            self._abandon_unconfirmed_order(oid)
            return self._checkout_locked(owner, v, offer, vehicle, scope)
        session = self._create_session(oid, original, created)
        return self._checkout_url(oid, original, session)

    def _recover_missing_session(self, oid, offer, created, inserted):
        if inserted:
            return None
        attached = self._attach_listed_session(oid, offer, created)
        if attached:
            return attached
        if time.time() - created > IDEMPOTENCY_WINDOW:
            return None
        try:
            session = self.provider.create(oid, offer)
        except StripeAPIError as exc:
            attached = self._attach_listed_session(oid, offer, created)
            if attached:
                return attached
            if 400 <= int(exc.status) < 500 and int(exc.status) != 409:
                return None
            raise
        except Exception:
            attached = self._attach_listed_session(oid, offer, created)
            if attached:
                return attached
            raise
        return self._store_session(oid, session)

    def _attach_listed_session(self, oid, offer, created):
        finder = getattr(self.provider, 'sessions_for_order', None)
        if finder is None:
            return None
        sessions = finder(oid, created)
        chosen = self._choose_session(sessions, oid, offer)
        if not chosen:
            return None
        return self._store_session(oid, chosen)

    def _choose_session(self, sessions, oid, offer):
        ranked = []
        for session in sessions or []:
            if not isinstance(session, dict):
                continue
            sid = session.get('id')
            if not SESSION_ID.fullmatch(str(sid or '')):
                continue
            if session.get('client_reference_id') not in (None, oid) and (
                    (session.get('metadata') or {}).get('order') != oid):
                continue
            status = session.get('status')
            paid = session.get('payment_status') == 'paid' and status == 'complete'
            rank = 0 if paid else 1 if status == 'open' else 2 if status == 'expired' else 3
            ranked.append((rank, session))
        if not ranked:
            return None
        ranked.sort(key=lambda item: item[0])
        return ranked[0][1]

    def _create_session(self, oid, offer, created):
        try:
            session = self.provider.create(oid, offer)
        except Exception:
            attached = self._attach_listed_session(oid, offer, created)
            if attached:
                return self.provider.retrieve(attached)
            raise
        self._store_session(oid, session)
        return session

    def _store_session(self, oid, session):
        sid = session.get('id') if isinstance(session, dict) else None
        if not SESSION_ID.fullmatch(str(sid or '')) or session.get('livemode') is not True:
            raise PermissionError()
        with closing(connect(self.path)) as db, db:
            db.execute('UPDATE commercial_orders SET sid=? WHERE id=? AND sid IS NULL AND phase=?',
                       (sid, oid, 'pending'))
            row = db.execute('SELECT sid,phase FROM commercial_orders WHERE id=?', (oid,)).fetchone()
        if not row or row[1] == 'paid':
            raise PermissionError()
        return row[0]

    def _checkout_url(self, oid, offer, session):
        if session['status'] != 'open':
            if session['status'] == 'expired' and session.get('payment_status') == 'unpaid':
                return dict(phase='expired')
            return dict(phase='pending')
        if (session['mode']!='payment' or session['currency']!='aud'
                or session['amount_total']!=OFFERS[offer][0]
                or session['client_reference_id']!=oid
                or urlsplit(session['url'])[:2] != ('https','checkout.stripe.com')):
            raise PermissionError()
        return dict(url=session['url'])

    def _release_unpaid_session(self, oid, owner, sid, session):
        status = session.get('status')
        payment_status = session.get('payment_status')
        if status == 'complete' and payment_status == 'paid':
            self.reconcile(oid, owner)
            return False
        if status == 'open' and payment_status != 'paid':
            expired = self.provider.expire(sid)
            if expired.get('status') == 'complete' or expired.get('payment_status') == 'paid':
                self.reconcile(oid, owner)
                return False
            if expired.get('status') != 'expired':
                raise RuntimeError('Open checkout could not be replaced')
        elif status not in ('expired', 'complete'):
            raise RuntimeError('Open checkout could not be replaced')
        with closing(connect(self.path)) as db, db:
            db.execute("""UPDATE commercial_orders SET phase='expired'
                          WHERE id=? AND owner=? AND phase='pending'""", (oid, owner))
        return True

    def _abandon_unconfirmed_order(self, oid):
        with closing(connect(self.path)) as db:
            row = db.execute('SELECT sid,phase,created,offer FROM commercial_orders WHERE id=?',
                             (oid,)).fetchone()
        if not row or row[1] != 'pending' or row[0]:
            return
        if getattr(self.provider, 'sessions_for_order', None) is None:
            raise RuntimeError('Checkout still being prepared')
        attached = self._attach_listed_session(oid, row[3], row[2])
        if attached:
            return
        with closing(connect(self.path)) as db, db:
            db.execute("""UPDATE commercial_orders SET phase='expired'
                          WHERE id=? AND sid IS NULL AND phase='pending'""", (oid,))

    def history(self, owner):
        with closing(connect(self.path)) as db:
            rows = db.execute("""SELECT o.state,o.plate,o.offer,o.phase,r.body FROM commercial_orders o
                LEFT JOIN commercial_reports r ON o.id=r.oid WHERE o.owner=? AND o.phase IN ('paid','used')
                ORDER BY o.created DESC,r.created DESC""",(owner,)).fetchall()
        return [dict(state=s,plate=p,offer=k,access=a,report=json.loads(b) if b else None)
                for s,p,k,a,b in rows]

    def generate(self, owner, v, make_report):
        scope = (owner,v.state,v.plate,hashlib.sha256(v.vin.encode()).hexdigest())
        with closing(connect(self.path)) as db:
            row = db.execute("""SELECT id,offer FROM commercial_orders WHERE owner=? AND state=?
                AND plate=? AND vehicle=? AND phase='paid'""",scope).fetchone()
        if not row:
            raise PermissionError()
        oid,offer = row
        report = make_report()
        if report.get('guidance_mode') is True:
            notice = report.get('notice')
            if not isinstance(notice, str) or 'AI-generated build guidance' not in notice:
                raise ValueError('AI guidance reports must carry the fitment disclaimer')
            if not isinstance(report.get('parts'), list):
                report['parts'] = []
        elif len(report.get('parts',[])) != 1:
            raise ValueError('Only independently verified single-part reports are supported')
        with closing(connect(self.path)) as db, db:
            if offer=='single' and not db.execute("""UPDATE commercial_orders SET phase='used'
                    WHERE id=? AND owner=? AND phase='paid'""",(oid,owner)).rowcount:
                raise PermissionError()
            db.execute('INSERT INTO commercial_reports VALUES (?,?,?,?)',
                       (uuid.uuid4().hex,oid,json.dumps(report),int(time.time())))
        return report
