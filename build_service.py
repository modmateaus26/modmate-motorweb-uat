"""Account-based builds on the API host. Legacy purchase recovery stays separate."""
from contextlib import closing
from http.cookies import SimpleCookie
import json
import os
from pathlib import Path
import time

from account_sessions import Sessions
from ai_build_engine import generate_build, generate_guidance
from ai_build_policy import (AI_GUIDANCE_NOTICE, ai_guidance_mode, build_request,
                             motorweb_guidance_identity, vehicle_key)
from build_database import connect
from commercial import Ledger, Stripe, eligible, log_failure, stripe_secret, ORIGIN, PURPOSE
from customer_auth import wrap_auth
from marketplace import Marketplace, handles as is_marketplace_path

GUIDANCE_PAGE = (
    '<p><strong>AI-generated build guidance.</strong> Recommendations are not independently '
    'verified fitment. Confirm fitment and local road legality with your workshop or parts '
    'supplier before ordering. Parts, fitting and engineering cost extra.</p>'
)


class Store:
    def __init__(self, path, provider, lookup, inventory, generate=generate_build):
        self.ledger = Ledger(path, provider)
        self.sessions = Sessions(path)
        self.marketplace = (
            Marketplace(path, self.sessions, ORIGIN) if os.getenv('MARKETPLACE_ENABLED') == 'true' else None
        )
        self.inventory, self.lookup, self.generate = inventory, lookup, generate
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS recovery_cursor
                       (owner TEXT PRIMARY KEY, last_id TEXT NOT NULL)""")
            db.execute("""CREATE TABLE IF NOT EXISTS commercial_limits
                       (owner TEXT PRIMARY KEY, available BIGINT NOT NULL)""")

    def webhook(self, event):
        obj = event.get('data',{}).get('object',{})
        meta = obj.get('metadata') or {}
        if meta.get('purpose') != PURPOSE:
            return False
        if event.get('livemode') is not True:
            raise PermissionError()
        if event.get('type') in ('checkout.session.completed','checkout.session.async_payment_succeeded'):
            phase = self.ledger.reconcile(meta['order'])
            if phase == 'pending' and obj.get('payment_status') == 'paid':
                raise RuntimeError('Pending provider confirmation')
        return True

    def throttle(self, owner):
        with closing(connect(self.ledger.path)) as db, db:
            now = int(time.time())
            return db.execute("""INSERT INTO commercial_limits VALUES (?,?)
                ON CONFLICT(owner) DO UPDATE SET available=excluded.available
                WHERE commercial_limits.available<=?""",(owner,now+10,now)).rowcount == 1

    def recover(self, owner):
        # Bound Stripe calls and resume the next batch even across worker restarts.
        with closing(connect(self.ledger.path)) as db, db:
            pending = db.execute("""SELECT id FROM commercial_orders
                WHERE owner=? AND phase='pending' AND sid IS NOT NULL
                AND id>COALESCE((SELECT last_id FROM recovery_cursor WHERE owner=?),'')
                ORDER BY id LIMIT 4""", (owner,owner)).fetchall()
            if len(pending)>3:
                db.execute("""INSERT INTO recovery_cursor(owner,last_id) VALUES (?,?)
                    ON CONFLICT(owner) DO UPDATE SET last_id=excluded.last_id""",
                    (owner,pending[2][0]))
            else:
                db.execute("DELETE FROM recovery_cursor WHERE owner=?", (owner,))
        for oid, in pending[:3]:
            self.ledger.reconcile(oid,owner)
        return len(pending)>3

    def action(self, owner, data):
        action = data['action']
        if action=='recover':
            more = self.recover(owner)
            return {'history':self.ledger.history(owner), 'more_pending':more}
        if action not in ('checkout','generate'):
            raise ValueError()
        if action=='checkout' and os.environ.get('BUILD_SALES_OPEN')!='true':
            raise PermissionError()
        guidance = ai_guidance_mode()
        reviewed = bool(self.inventory.get('parts') and self.inventory.get('factory'))
        if not guidance and not reviewed:
            raise PermissionError()
        reg = vehicle_key(data['state'],data['plate'])
        record = self.lookup(reg)
        if not record or not record.get('vin'):
            raise PermissionError()
        v = vehicle_key(reg.state, reg.plate, record['vin'])
        mode, budget = data['mode'],data['budget']
        identity = parts = None
        verified = False
        if reviewed:
            try:
                identity, parts = eligible(record,self.inventory['factory'],self.inventory['parts'],
                                           v.state, mode,budget)
                verified = True
            except PermissionError:
                if not guidance:
                    raise
        if not verified:
            if not guidance:
                raise PermissionError()
            identity, parts = motorweb_guidance_identity(record), []
        request = build_request(mode,v,identity,budget,guidance=not verified)
        if action=='checkout':
            return self.ledger.checkout(owner,v,data['offer'])
        def produce():
            if verified:
                # Only one independently approved part per initial report.
                result = self.generate(request,parts)
                if len(result['parts'])!=1 or result['parts'][0]['id'] not in {p['id'] for p in parts}:
                    raise ValueError()
                result.update(identity=identity,goal=mode)
                return result
            result = generate_guidance(request) if self.generate is generate_build else self.generate(request,parts)
            if not isinstance(result, dict):
                raise ValueError()
            result.update(identity=identity,goal=mode,guidance_mode=True,notice=AI_GUIDANCE_NOTICE)
            result.setdefault('parts', [])
            result.setdefault('parts_total_cents', 0)
            return result
        return self.ledger.generate(owner,v,produce)

    def handles_marketplace(self, path):
        return self.marketplace is not None and is_marketplace_path(path)

    def __call__(self, env, start):
        if self.handles_marketplace(env.get('PATH_INFO') or '/'):
            return self.marketplace(env, start)
        def reply(status, body, mime='application/json'):
            start(status,[('Content-Type',mime),('Cache-Control','no-store'),
                          ('Referrer-Policy','same-origin'),('X-Content-Type-Options','nosniff'),
                          ('Content-Security-Policy',"default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")])
            return [body if isinstance(body,bytes) else json.dumps(body).encode()]
        path = env['PATH_INFO']
        try:
            if env['REQUEST_METHOD']=='GET' and path in ('/builds','/builds.js','/builds.css'):
                name,mime = {'/builds':('builds.html','text/html; charset=utf-8'),
                             '/builds.js':('builds.js','text/javascript'),
                             '/builds.css':('builds.css','text/css')}[path]
                body = Path(__file__).with_name(name).read_bytes()
                if path == '/builds' and self.marketplace is not None:
                    body = body.replace(b'<!-- marketplace-link -->',
                                        b'<p><a href="/marketplace">Second-hand parts marketplace</a></p>')
                reviewed = bool(self.inventory.get('factory') and self.inventory.get('parts'))
                guidance = ai_guidance_mode()
                if path == '/builds' and os.getenv('BUILD_SALES_OPEN') != 'true':
                    block = b'purchase' if reviewed or guidance else b'planner'
                    start_tag = b'<!-- ' + block + b' -->'
                    end_tag = b'<!-- end ' + block + b' -->'
                    before, _, tail = body.partition(start_tag)
                    body = before + b'<p>New AI build purchases are currently closed.</p>' + tail.partition(end_tag)[2]
                if path == '/builds' and guidance:
                    for start_tag, end_tag in ((b'<!-- eligibility -->', b'<!-- end eligibility -->'),
                                               (b'<!-- guidance-banner -->', b'<!-- end guidance-banner -->')):
                        if start_tag in body:
                            before, _, tail = body.partition(start_tag)
                            body = before + GUIDANCE_PAGE.encode() + tail.partition(end_tag)[2]
                return reply('200 OK',body,mime)
            token = SimpleCookie(env.get('HTTP_COOKIE','')).get('__Host-stb_session')
            owner = self.sessions.account(token.value) if token else None
            if not owner:
                return reply('401 Unauthorized',{'error':'Sign in first.'})
            if env['REQUEST_METHOD']=='GET':
                return reply('200 OK',{'history':self.ledger.history(owner)})
            if env['REQUEST_METHOD']!='POST' or env.get('HTTP_ORIGIN')!=ORIGIN:
                raise PermissionError()
            n = int(env.get('CONTENT_LENGTH') or 0)
            if not 0<n<=2048 or env.get('CONTENT_TYPE')!='application/json':
                raise ValueError()
            data = json.loads(env['wsgi.input'].read(n))
            if not isinstance(data,dict):
                raise ValueError()
            limit = ('recovery:' if data.get('action')=='recover' else 'build:') + owner
            if not self.throttle(limit):
                return reply('429 Too Many Requests',{'error':'Wait ten seconds before retrying.'})
            return reply('200 OK',self.action(owner,data))
        except PermissionError:
            return reply('403 Forbidden',{'error':'No verified fitment or purchase access. Check My builds before paying.'})
        except (KeyError,ValueError,TypeError):
            return reply('400 Bad Request',{'error':'Check registration, goal and budget. No report was saved.'})
        except Exception as exc:
            log_failure(exc)
            return reply('500 Internal Server Error',
                         {'error':'The request could not be completed. Please try again shortly.'})


def configure(lookup):
    path = os.environ['BUILD_DATABASE_URL']
    if not path.startswith(('postgresql://','postgres://')):
        raise RuntimeError('Dedicated production PostgreSQL required')
    import psycopg
    from build_readiness import check
    if check(path, psycopg.connect) != 'ready':
        raise RuntimeError('Application database permissions or TLS not verified')
    if os.environ.get('BUILD_SALES_OPEN')=='true':
        if not (os.getenv('AI_BUILD_ENABLED')=='true' and os.getenv('OPENAI_API_KEY')
                and os.getenv('AI_BUILD_MODEL') and os.getenv('STRIPE_WEBHOOK_SECRET')
                and stripe_secret().startswith(('sk_live_','rk_live_'))):
            raise RuntimeError('Missing commercial configuration')
    inventory = json.loads(os.getenv('BUILD_APPROVED_INVENTORY','{}'))
    store = Store(path,Stripe(),lookup,inventory)
    return store, wrap_auth(store,store.sessions,path,ORIGIN)
