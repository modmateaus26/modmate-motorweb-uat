"""Isolated business application intake. No report, merch or payment integration.

Mount wrap_business_intake only in an intentionally configured preview/backend.
Supports SQLite for local QA and PostgreSQL via psycopg for a persistent service.
The HTTP route is write-only; administration and outbox jobs are private CLI tasks.
"""
import argparse
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
import re
import secrets
import smtplib
import sqlite3
import ssl
import time
from email.message import EmailMessage
from urllib.parse import urlsplit

PATH = "/api/business-enquiries"
PLANS = {"basic": (0, 0), "featured_founding": (4900, 7900),
         "featured": (7900, 7900), "premium": (14900, 14900)}
TYPES = {"general","driver","workshop","supplier","catalogue","advertising","business","support"}
SPECIALTIES = {"Performance tuning","Dyno tuning","Exhaust fabrication","Suspension and brakes",
               "4WD upgrades","Auto electrical","General performance workshop"}
MAX_BODY = 16384
RATE_WINDOW = 900
RATE_LIMIT = 12
REFERENCE = re.compile(r"STB-[A-F0-9]{24}\Z")
ID = re.compile(r"[A-Za-z0-9_-]{20,80}\Z")
EMAIL = re.compile(r"[^\s@]+@[^\s@]+\.[^\s@]+\Z")


class IntakeError(Exception):
    def __init__(self, status, code):
        super().__init__(code)
        self.status, self.code = status, code


def invalid(code="invalid_application"):
    raise IntakeError("400 Bad Request", code)


def field(body, key, limit, optional=False):
    value = body.get(key, "")
    if not isinstance(value, str) or len(value) > limit or "\x00" in value:
        invalid()
    value = value.strip()
    if not optional and not value:
        invalid()
    return value


def validate(body):
    if not isinstance(body, dict):
        invalid()
    request_id = body.get("request_id")
    if not isinstance(request_id, str) or not ID.fullmatch(request_id):
        invalid("invalid_request_id")
    if body.get("honeypot", "") != "":
        invalid("spam_check")
    source = body.get("source")
    email = field(body,"email",120).lower()
    if not EMAIL.fullmatch(email):
        invalid()
    if source == "contact":
        typ = field(body,"enquiry_type",32)
        if typ not in TYPES:
            invalid()
        data = {"source":source,"email":email,"name":field(body,"name",80),
                "enquiry_type":typ,"message":field(body,"message",2000)}
    elif source == "workshop":
        plan = field(body,"plan",32)
        specialty = field(body,"specialty",80)
        if plan not in PLANS or specialty not in SPECIALTIES or body.get("confirmation") is not True:
            invalid()
        phone = field(body,"phone",40)
        if not re.fullmatch(r"[+0-9 ()-]{7,40}", phone) or len(re.sub(r"\D","",phone)) < 7:
            invalid()
        website = field(body,"website",300,optional=True)
        if website:
            try:
                uri=urlsplit(website)
                if uri.scheme not in ("https","http") or not uri.hostname or uri.username or uri.password:
                    invalid()
            except ValueError:
                invalid()
        data = {"source":source,"email":email,"plan":plan,"business":field(body,"business",80),
                "contact":field(body,"contact",60),"phone":phone,"location":field(body,"location",80),
                "website":website,"specialty":specialty,"details":field(body,"details",600),
                "confirmation":True}
    else:
        invalid()
    # Never accept client-supplied prices, approval flags, or extra metadata.
    return request_id, data


SCHEMA = (
    "CREATE TABLE IF NOT EXISTS stb_intake_lock (id INTEGER PRIMARY KEY)",
    """CREATE TABLE IF NOT EXISTS stb_intake (
        reference TEXT PRIMARY KEY, request_id TEXT NOT NULL UNIQUE, fingerprint TEXT NOT NULL,
        source TEXT NOT NULL, payload TEXT NOT NULL, created BIGINT NOT NULL,
        status TEXT NOT NULL DEFAULT 'pending', approved_plan TEXT, approved_at BIGINT)""",
    """CREATE TABLE IF NOT EXISTS stb_intake_requests (
        request_id TEXT PRIMARY KEY, reference TEXT NOT NULL REFERENCES stb_intake(reference),
        fingerprint TEXT NOT NULL)""",
    "CREATE INDEX IF NOT EXISTS stb_intake_fingerprint ON stb_intake(fingerprint,created)",
    """CREATE TABLE IF NOT EXISTS stb_intake_rate (
        client TEXT NOT NULL, window BIGINT NOT NULL, count INTEGER NOT NULL, PRIMARY KEY(client,window))""",
    """CREATE TABLE IF NOT EXISTS stb_founding_slots (
        slot INTEGER PRIMARY KEY CHECK(slot BETWEEN 1 AND 5),
        reference TEXT NOT NULL UNIQUE REFERENCES stb_intake(reference), workshop_key TEXT NOT NULL UNIQUE)""",
    """CREATE TABLE IF NOT EXISTS stb_intake_outbox (
        reference TEXT PRIMARY KEY REFERENCES stb_intake(reference),
        status TEXT NOT NULL DEFAULT 'pending', attempts INTEGER NOT NULL DEFAULT 0,
        available_at BIGINT NOT NULL, lease TEXT, notified_at BIGINT)""",
)


class Store:
    def __init__(self, database, rate_secret):
        if not database or len(rate_secret) < 32:
            raise ValueError("Persistent database and at least 32-character rate secret required")
        self.database, self.secret = database, rate_secret.encode()
        self.pg = database.startswith(("postgres://","postgresql://"))
        if not self.pg and database == ":memory:":
            raise ValueError("Use a persistent local SQLite file")
        with self.transaction(lock=False) as db:
            for sql in SCHEMA:
                self.execute(db,sql)
            self.execute(db,"INSERT INTO stb_intake_lock(id) VALUES (1) ON CONFLICT DO NOTHING")

    def connect(self):
        if self.pg:
            import psycopg
            return psycopg.connect(self.database,connect_timeout=5)
        db=sqlite3.connect(self.database,timeout=10)
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def execute(self,db,sql,args=()):
        return db.execute(sql.replace("?", "%s") if self.pg else sql,args)

    @contextmanager
    def transaction(self,lock=True):
        db=self.connect()
        try:
            if not self.pg:
                db.execute("BEGIN IMMEDIATE")
            elif lock:
                self.execute(db, "SELECT id FROM stb_intake_lock WHERE id=1 FOR UPDATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def rate_key(self,client):
        return hmac.new(self.secret, str(client).encode(), hashlib.sha256).hexdigest()

    def submit(self, body, client, now=None):
        request_id,data=validate(body)
        now=int(time.time()) if now is None else int(now)
        payload=json.dumps(data,sort_keys=True,separators=(",",":"),ensure_ascii=False)
        fingerprint=hashlib.sha256(payload.encode()).hexdigest()
        key=self.rate_key(client)
        window=now//RATE_WINDOW
        with self.transaction() as db:
            row=self.execute(db,"SELECT reference,fingerprint FROM stb_intake_requests WHERE request_id=?",(request_id,)).fetchone()
            if row:
                if row[1]!=fingerprint:
                    raise IntakeError("409 Conflict","request_id_reused")
                return row[0],False
            # Persist the rate counter even for duplicate content under fresh request IDs.
            self.execute(db,"DELETE FROM stb_intake_rate WHERE window<?",(window-4,))
            row=self.execute(db,"SELECT count FROM stb_intake_rate WHERE client=? AND window=?",(key,window)).fetchone()
            if row and row[0]>=RATE_LIMIT:
                raise IntakeError("429 Too Many Requests","try_again_later")
            self.execute(db,"INSERT INTO stb_intake_rate(client,window,count) VALUES (?,?,1) ON CONFLICT(client,window) DO UPDATE SET count=stb_intake_rate.count+1",(key,window))
            # Identical content retried with a fresh ID within 24h returns the existing receipt.
            row=self.execute(db,"SELECT reference FROM stb_intake WHERE fingerprint=? AND created>=? ORDER BY created DESC LIMIT 1",(fingerprint,now-86400)).fetchone()
            if row:
                self.execute(db,"INSERT INTO stb_intake_requests(request_id,reference,fingerprint) VALUES (?,?,?)",(request_id,row[0],fingerprint))
                return row[0],False
            reference="STB-"+secrets.token_hex(12).upper()
            self.execute(db,"INSERT INTO stb_intake(reference,request_id,fingerprint,source,payload,created) VALUES (?,?,?,?,?,?)",
                         (reference,request_id,fingerprint,data["source"],payload,now))
            self.execute(db,"INSERT INTO stb_intake_requests(request_id,reference,fingerprint) VALUES (?,?,?)",(request_id,reference,fingerprint))
            self.execute(db,"INSERT INTO stb_intake_outbox(reference,available_at) VALUES (?,?)",(reference,now))
            return reference,True

    def lookup(self, reference):
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Invalid reference")
        with self.transaction() as db:
            row=self.execute(db,"SELECT source,payload,created,status,approved_plan,approved_at FROM stb_intake WHERE reference=?",(reference,)).fetchone()
            if not row:
                raise ValueError("Unknown reference")
            return dict(reference=reference,source=row[0],payload=json.loads(row[1]),created=row[2],
                        status=row[3],approved_plan=row[4],approved_at=row[5])

    def list_pending(self):
        with self.transaction() as db:
            rows=self.execute(db,"SELECT reference,source,created,status FROM stb_intake ORDER BY created DESC,reference").fetchall()
        return [dict(reference=r[0],source=r[1],created=r[2],status=r[3]) for r in rows]

    def approve(self,reference,now=None):
        """Restricted operator action. No billing, publication, or external message."""
        if not REFERENCE.fullmatch(reference):
            raise ValueError("Invalid reference")
        now=int(time.time()) if now is None else int(now)
        with self.transaction() as db:
            row=self.execute(db,"SELECT source,payload,status,approved_plan FROM stb_intake WHERE reference=?",(reference,)).fetchone()
            if not row or row[0]!="workshop":
                raise ValueError("Workshop application required")
            data=json.loads(row[1])
            plan=data["plan"]
            if row[2]=="approved":
                return row[3]
            if row[2]!="pending":
                raise ValueError("Application is not pending")
            if plan=="featured_founding":
                # Serialised with an explicit lock on PostgreSQL and BEGIN IMMEDIATE on SQLite.
                # Normalised business identity stops repeated applications taking multiple slots.
                norm=lambda x: re.sub(r"[^a-z0-9]","",x.casefold())
                workshop_key=hashlib.sha256((norm(data["business"])+"|"+norm(data["location"])).encode()).hexdigest()
                existing=self.execute(db,"SELECT slot FROM stb_founding_slots WHERE workshop_key=?",(workshop_key,)).fetchone()
                if existing:
                    raise ValueError("This workshop already has a founding allocation; review the original application")
                used={r[0] for r in self.execute(db,"SELECT slot FROM stb_founding_slots").fetchall()}
                slot=next((i for i in range(1,6) if i not in used),None)
                if slot is None:
                    raise ValueError("Founding offer exhausted; leave pending and obtain explicit agreement to a new standard application")
                self.execute(db,"INSERT INTO stb_founding_slots(slot,reference,workshop_key) VALUES (?,?,?)",(slot,reference,workshop_key))
            self.execute(db,"UPDATE stb_intake SET status='approved',approved_plan=?,approved_at=? WHERE reference=?",(plan,now,reference))
            return plan

    def notify_one(self,send,now=None):
        """Send one reference-only notification with lease/retry. Injectable for safe tests."""
        now=int(time.time()) if now is None else int(now)
        lease=secrets.token_hex(16)
        with self.transaction() as db:
            row=self.execute(db,"""SELECT o.reference,i.source,o.attempts FROM stb_intake_outbox o
                JOIN stb_intake i ON i.reference=o.reference
                WHERE o.status IN ('pending','sending') AND o.available_at<=?
                ORDER BY o.available_at,o.reference LIMIT 1""",(now,)).fetchone()
            if not row:
                return None
            ref,source,attempts=row
            self.execute(db,"UPDATE stb_intake_outbox SET status='sending',lease=?,available_at=?,attempts=attempts+1 WHERE reference=?",(lease,now+300,ref))
        try:
            send(ref,source)
        except Exception:
            with self.transaction() as db:
                self.execute(db,"UPDATE stb_intake_outbox SET status='pending',lease=NULL,available_at=? WHERE reference=? AND lease=?",
                             (now+min(3600,60*2**min(attempts,6)),ref,lease))
            return False
        with self.transaction() as db:
            self.execute(db,"UPDATE stb_intake_outbox SET status='sent',notified_at=?,lease=NULL WHERE reference=? AND lease=?",(now,ref,lease))
        return True


def create_intake_app(store, allowed_origins):
    origins=frozenset(allowed_origins)
    def valid_origin(origin):
        if not isinstance(origin,str):
            return False
        try:
            u=urlsplit(origin)
            return (bool(u.hostname) and not (u.username or u.password or u.path or u.query or u.fragment)
                    and origin==u.scheme+"://"+u.netloc and
                    (u.scheme=="https" or (u.scheme=="http" and u.hostname in ("127.0.0.1","localhost") and u.port is not None)))
        except ValueError:
            return False
    if not origins or not all(valid_origin(o) for o in origins):
        raise ValueError("Exact HTTPS origins (or local QA origins) required")

    def application(env,start):
        origin=env.get("HTTP_ORIGIN","")
        headers=[("Cache-Control","no-store"),("X-Content-Type-Options","nosniff"),("Vary","Origin")]
        if origin in origins:
            headers.append(("Access-Control-Allow-Origin",origin))
        def reply(status,value):
            start(status,headers+[("Content-Type","application/json; charset=utf-8")])
            return [json.dumps(value,separators=(",",":")).encode()]
        if env.get("PATH_INFO")!=PATH:
            return reply("404 Not Found",{"error":"not_found"})
        if origin not in origins:
            return reply("403 Forbidden",{"error":"origin_not_allowed"})
        method=env.get("REQUEST_METHOD")
        if method=="OPTIONS":
            if env.get("HTTP_ACCESS_CONTROL_REQUEST_METHOD","POST")!="POST":
                return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
            start("204 No Content",headers+[("Access-Control-Allow-Methods","POST, OPTIONS"),
                ("Access-Control-Allow-Headers","Content-Type, Accept"),("Access-Control-Max-Age","600")])
            return [b""]
        if method!="POST":
            return reply("405 Method Not Allowed",{"error":"method_not_allowed"})
        try:
            if env.get("CONTENT_TYPE","").split(";",1)[0].lower().strip()!="application/json":
                return reply("415 Unsupported Media Type",{"error":"json_required"})
            try:
                n=int(env.get("CONTENT_LENGTH") or "0")
            except (ValueError,TypeError):
                invalid()
            if n>MAX_BODY:
                return reply("413 Payload Too Large",{"error":"payload_too_large"})
            if not 0<n<=MAX_BODY:
                invalid()
            raw=env["wsgi.input"].read(n)
            if len(raw)!=n:
                invalid()
            try:
                body=json.loads(raw.decode("utf-8"))
            except (ValueError,UnicodeError):
                invalid()
            reference,created=store.submit(body,env.get("REMOTE_ADDR","unknown"))
            return reply("201 Created" if created else "200 OK",{"accepted":True,"reference":reference})
        except IntakeError as e:
            if e.status.startswith("429"):
                headers.append(("Retry-After",str(RATE_WINDOW)))
            return reply(e.status,{"accepted":False,"error":e.code})
        except Exception:
            # No PII, secret, or database exception is placed in a response or log.
            return reply("503 Service Unavailable",{"accepted":False,"error":"intake_unavailable"})
    return application


def wrap_business_intake(existing_app, intake_app):
    """Exact-path middleware; all legacy routes and responses pass unchanged."""
    def application(env,start):
        if env.get("PATH_INFO")==PATH:
            return intake_app(env,start)
        return existing_app(env,start)
    return application


def configure_business_intake(existing_app):
    """Mount intake when the staging frontend origin is explicitly configured."""
    configured_origins = os.getenv("BUSINESS_INTAKE_ORIGINS", "").strip()
    if not configured_origins:
        return existing_app
    origins = [origin.strip() for origin in configured_origins.split(",")]
    return wrap_business_intake(existing_app, create_intake_app(configured_store(), origins))


def smtp_sender():
    """Explicit operator-configured notification delivery; never used by local QA."""
    host=os.environ["BUSINESS_SMTP_HOST"]
    username=os.environ["BUSINESS_SMTP_USERNAME"]
    password=os.environ["BUSINESS_SMTP_PASSWORD"]
    sender=os.environ["BUSINESS_SMTP_FROM"]
    inbox=os.environ["BUSINESS_NOTIFICATION_INBOX"]
    if not EMAIL.fullmatch(sender) or not EMAIL.fullmatch(inbox):
        raise ValueError("Valid configured sender and business inbox required")
    port=int(os.environ.get("BUSINESS_SMTP_PORT","587"))
    def send(ref,source):
        msg=EmailMessage()
        msg["From"]=sender;msg["To"]=inbox
        msg["Subject"]="ShopTheBuild intake "+ref
        msg.set_content("A new "+source+" enquiry has been saved. Reference: "+ref+".\nReview it using the private intake administration command. No payment has been taken.")
        with smtplib.SMTP(host,port,timeout=15) as client:
            client.starttls(context=ssl.create_default_context())
            client.login(username,password)
            client.send_message(msg)
    return send


def configured_store():
    return Store(os.environ["BUSINESS_INTAKE_DATABASE"],os.environ["BUSINESS_INTAKE_RATE_SECRET"])


def main():
    parser=argparse.ArgumentParser(description="Private ShopTheBuild intake administration")
    sub=parser.add_subparsers(dest="command",required=True)
    sub.add_parser("list")
    show=sub.add_parser("show");show.add_argument("reference")
    approve=sub.add_parser("approve");approve.add_argument("reference")
    sub.add_parser("notify-one")
    args=parser.parse_args()
    store=configured_store()
    if args.command=="list":
        print(json.dumps(store.list_pending(),indent=2))
    elif args.command=="show":
        print(json.dumps(store.lookup(args.reference),indent=2,ensure_ascii=False))
    elif args.command=="approve":
        plan=store.approve(args.reference)
        print(json.dumps({"approved_plan":plan,"intro_monthly_cents":PLANS[plan][0],"standard_monthly_cents":PLANS[plan][1],"payment_started":False,"published":False}))
    else:
        result=store.notify_one(smtp_sender())
        if result is False:
            raise SystemExit("Notification unsuccessful; queued for retry")
        print("Notification sent" if result else "No eligible queued notification")


if __name__=="__main__":
    main()
