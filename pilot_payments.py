"""Render sandbox only. A paid order is the durable registration entitlement."""
import time
import uuid
from contextlib import closing
from urllib.parse import urlsplit

from build_database import connect
from build_orders import Orders
from staging_payment_reconcile import identifier, stripe_get

ORIGIN = 'https://shopthebuild-build-staging.onrender.com'
PRICES = {'single': 110, 'unlimited': 500}


class OneOff:
    def __init__(self, path, create, eligible, get=stripe_get):
        self.path, self.create, self.eligible, self.get = path, create, eligible, get
        Orders(path)
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS pilot_checkout(
                oid TEXT PRIMARY KEY, sid TEXT UNIQUE, created BIGINT NOT NULL,
                expired INTEGER NOT NULL DEFAULT 0)""")
            db.execute("""CREATE TABLE IF NOT EXISTS pilot_throttle(
                account TEXT PRIMARY KEY, available BIGINT NOT NULL)""")

    def throttle(self, account, seconds):
        with closing(connect(self.path)) as db, db:
            now = int(time.time())
            changed = db.execute("""INSERT INTO pilot_throttle(account,available) VALUES(?,?)
                ON CONFLICT(account) DO UPDATE SET available=excluded.available
                WHERE pilot_throttle.available<=?""", (account, now+seconds, now))
            return changed.rowcount == 1

    def history(self, account):
        with closing(connect(self.path)) as db:
            rows = db.execute("""SELECT plate,offer,amount,consumed,created FROM build_orders
                LEFT JOIN pilot_checkout ON oid=id WHERE account=? AND state='VIC' AND vin=''
                AND plate IN ('PILOTGT','PILOTGTS') AND payment_id IS NOT NULL
                AND offer IN ('single','unlimited') ORDER BY created DESC""", (account,)).fetchall()
        return [dict(plate=p, offer=o, cents=c, used=bool(u), created=t) for p,o,c,u,t in rows]

    def active(self, account, v):
        if not account or v.state != 'VIC' or v.plate not in ('PILOTGT','PILOTGTS') or v.vin:
            raise PermissionError()
        with closing(connect(self.path)) as db:
            return db.execute("""SELECT id,offer FROM build_orders WHERE account=? AND state=?
                AND plate=? AND vin='' AND payment_id IS NOT NULL AND consumed=0 AND
                ((offer='single' AND amount=110) OR (offer='unlimited' AND amount=500))
                ORDER BY offer DESC LIMIT 1""", (account,v.state,v.plate)).fetchone()

    def recover(self, account, v):
        """Recover a missed return or webhook. Never create a session on lookup."""
        active = self.active(account, v)
        if active:
            return active
        with closing(connect(self.path)) as db:
            row = db.execute("""SELECT sid FROM pilot_checkout JOIN build_orders ON oid=id
                WHERE account=? AND state=? AND plate=? AND vin='' AND consumed=0
                AND payment_id IS NULL AND sid IS NOT NULL AND expired=0
                ORDER BY created DESC LIMIT 1""", (account,v.state,v.plate)).fetchone()
        if not row:
            return self.active(account, v)
        sid = identifier(row[0], 'cs_test_')
        if not self.throttle('recover:'+sid, 3):
            return self.active(account, v)
        session = self.get('checkout/sessions/'+sid)
        if session.get('id') != sid or session.get('livemode') is not False:
            raise PermissionError()
        if session.get('status') == 'complete' and session.get('payment_status') == 'paid':
            self.verify(sid, account)
        elif session.get('status') == 'expired':
            with closing(connect(self.path)) as db, db:
                db.execute('UPDATE pilot_checkout SET expired=1 WHERE sid=?', (sid,))
        return self.active(account, v)

    def checkout(self, account, v, offer):
        if offer not in PRICES or self.eligible(v) is not True:
            raise ValueError('Unavailable vehicle or offer')
        if self.active(account, v):
            return {'access':True}
        with closing(connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute("""SELECT id,offer,sid,payment_id,created FROM build_orders
                LEFT JOIN pilot_checkout ON oid=id WHERE account=? AND state=? AND plate=?
                AND vin='' AND consumed=0 AND offer IN ('single','unlimited')
                AND (payment_id IS NOT NULL OR expired=0)
                ORDER BY payment_id IS NOT NULL DESC LIMIT 1""", (account,v.state,v.plate)).fetchone()
            if row:
                oid, original, sid, paid, created = row
                if paid:
                    return {'access':True}
            else:
                oid, original, sid, created = uuid.uuid4().hex, offer, None, int(time.time())
                db.execute("INSERT INTO build_orders(id,account,state,plate,vin,offer,amount) VALUES(?,?,?,?,?,?,?)",
                           (oid,account,v.state,v.plate,'',offer,PRICES[offer]))
                db.execute("INSERT INTO pilot_checkout(oid,created) VALUES(?,?)", (oid,created))
        if sid:
            session = self.get('checkout/sessions/'+sid)
            if session.get('id') != sid or session.get('livemode') is not False:
                raise PermissionError()
            if session.get('status') == 'expired':
                with closing(connect(self.path)) as db, db:
                    db.execute('UPDATE pilot_checkout SET expired=1 WHERE oid=?', (oid,))
                return {'expired':True}
            if session.get('status') == 'complete':
                self.verify(sid, account)
                return {'access':True}
        else:
            if time.time()-created > 82800:
                raise PermissionError('Review pending checkout before retry')
            metadata = {'order_id':oid, 'purpose':'pilot_once', 'offer':original}
            session = self.create(mode='payment',
                client_reference_id=oid, metadata=metadata, payment_intent_data={'metadata':metadata},
                line_items=[{'quantity':1,'price_data':{'currency':'aud','unit_amount':PRICES[original],
                    'product_data':{'name':'ShopTheBuild · '+('Single Build' if original=='single' else 'Unlimited Builds for one registration')}}}],
                success_url=ORIGIN+'/?session_id={CHECKOUT_SESSION_ID}', cancel_url=ORIGIN+'/?cancelled=1&pilot='+v.plate)
            sid = identifier(session['id'], 'cs_test_')
            if session.get('livemode') is not False:
                raise PermissionError()
            with closing(connect(self.path)) as db, db:
                db.execute('UPDATE pilot_checkout SET sid=? WHERE oid=? AND sid IS NULL', (sid,oid))
        if original != offer:
            return {'pending':original}
        url = session['url']
        if session.get('status') != 'open' or urlsplit(url).netloc != 'checkout.stripe.com' or not url.startswith('https://'):
            raise PermissionError()
        return {'checkout_url':url, 'order_id':oid}

    def verify(self, sid, account=None):
        sid = identifier(sid, 'cs_test_')
        with closing(connect(self.path)) as db:
            row = db.execute("""SELECT oid,account,offer,amount,plate FROM pilot_checkout
                JOIN build_orders ON id=oid WHERE sid=? AND expired=0""", (sid,)).fetchone()
        if not row or (account is not None and account != row[1]):
            raise PermissionError()
        oid, owner, offer, amount, plate = row
        route = 'checkout/sessions/'+sid
        s = self.get(route)
        if not (s.get('id') == sid and s.get('livemode') is False and s.get('mode') == 'payment'
                and s.get('status') == 'complete' and s.get('payment_status') == 'paid'
                and s.get('currency') == 'aud' and type(s.get('amount_total')) is int
                and s['amount_total'] == amount == PRICES[offer] and s.get('client_reference_id') == oid
                and s.get('metadata') == {'order_id':oid,'purpose':'pilot_once','offer':offer}):
            raise PermissionError()
        items = self.get(route+'/line_items')
        line, = items['data']
        price = line['price']
        if not (items.get('has_more') is False and type(line['quantity']) is int and line['quantity']==1
                and price['type']=='one_time' and price['currency']=='aud' and price['livemode'] is False
                and type(price['unit_amount']) is int and price['unit_amount']==amount):
            raise PermissionError()
        pi = identifier(s['payment_intent'],'pi_')
        with closing(connect(self.path)) as db, db:
            if not db.execute("""UPDATE build_orders SET payment_id=? WHERE id=? AND account=?
                AND (payment_id IS NULL OR payment_id=?)""", (pi,oid,owner,pi)).rowcount:
                raise PermissionError()
        return {'verified':True, 'offer':offer,'cents':amount,'plate':plate}
