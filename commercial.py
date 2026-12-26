"""One-off production purchases. Never create orders from a Stripe callback."""
import hashlib
import json
import os
import re
import time
import uuid
from contextlib import closing
from urllib.parse import urlsplit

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
        secret = os.environ['STRIPE_SECRET_KEY']
        if not secret.startswith(('sk_live_', 'rk_live_')):
            raise RuntimeError('Production Stripe configuration required')
        headers = {'Authorization': 'Bearer ' + secret}
        if key:
            headers['Idempotency-Key'] = key
        response = requests.request('POST' if form else 'GET',
            'https://api.stripe.com/v1/' + route, headers=headers, data=form,
            timeout=12, allow_redirects=False)
        response.raise_for_status()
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
        if not re.fullmatch('cs_live_[a-zA-Z0-9]+', sid):
            raise ValueError()
        return self.request('checkout/sessions/'+sid+'?expand[]=line_items')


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
            row = db.execute('SELECT owner,offer,sid,phase FROM commercial_orders WHERE id=?',
                             (oid,)).fetchone()
        if not row or (owner is not None and row[0] != owner):
            raise PermissionError()
        account, offer, sid, phase = row
        if phase != 'pending':
            return phase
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
        with closing(connect(self.path)) as db, db:
            db.execute("""INSERT INTO commercial_orders(id,owner,state,plate,vehicle,offer,created,phase)
                VALUES (?,?,?,?,?,?,?,'pending') ON CONFLICT DO NOTHING""",
                (uuid.uuid4().hex,*scope,vehicle,offer,int(time.time())))
            oid,vin,original,created,sid,phase = db.execute("""SELECT id,vehicle,offer,created,sid,phase
                FROM commercial_orders WHERE owner=? AND state=? AND plate=?
                AND phase IN ('paid','pending')""",scope).fetchone()
        if vin != vehicle:
            raise PermissionError()
        if sid:
            phase = self.reconcile(oid, owner)
        if phase != 'pending' or original != offer:
            return dict(phase=phase,offer=original)
        if not sid:
            if time.time()-created > 82800:
                raise RuntimeError('Manual checkout reconciliation required')
            session = self.provider.create(oid, offer)
            sid = session['id']
            if not re.fullmatch('cs_live_[A-Za-z0-9]+',sid) or session['livemode'] is not True:
                raise PermissionError()
            with closing(connect(self.path)) as db, db:
                db.execute('UPDATE commercial_orders SET sid=? WHERE id=? AND sid IS NULL',(sid,oid))
        else:
            session = self.provider.retrieve(sid)
        if session['status'] != 'open':
            return dict(phase='pending')
        if (session['mode']!='payment' or session['currency']!='aud'
                or session['amount_total']!=OFFERS[offer][0]
                or session['client_reference_id']!=oid
                or urlsplit(session['url'])[:2] != ('https','checkout.stripe.com')):
            raise PermissionError()
        return dict(url=session['url'])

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
