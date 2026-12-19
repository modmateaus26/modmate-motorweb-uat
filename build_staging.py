"""Isolated Stripe test checkout staging service; never accepts live keys."""

import os
import json
import urllib.parse
import urllib.request
from build_routes import build_routes
from account_sessions import Sessions
from garage_store import Garage
from build_orders import Orders
from build_subscriptions import Subscriptions
from staging_payment_reconcile import reconcile


import sqlite3
from functools import lru_cache
from contextlib import closing
from pathlib import Path
from http.cookies import SimpleCookie
from login_routes import login_routes
from login_challenges import LoginChallenges
from ai_build_policy import vehicle_key, build_request
from ai_build_advisor import advisor_input
from ai_build_engine import generate_build
from verified_catalogue import verified_parts
from build_checkout_service import start_checkout
from build_report_service import create_report
from staging_payment_reconcile import identifier, stripe_get
from stripe_build_webhook import verified_event


def stripe_create(**params):
    key = os.environ.get("STRIPE_TEST_SECRET_KEY", "")
    if not key.startswith(("sk_test_", "rk_test_")):
        raise RuntimeError("Test Stripe credentials required")

    def flatten(value, prefix=""):
        if isinstance(value, dict):
            for k, v in value.items():
                yield from flatten(v, f"{prefix}[{k}]" if prefix else k)
        elif isinstance(value, list):
            for i, v in enumerate(value):
                yield from flatten(v, f"{prefix}[{i}]")
        else:
            yield prefix, str(value)

    req = urllib.request.Request(
        "https://api.stripe.com/v1/checkout/sessions",
        data=urllib.parse.urlencode(list(flatten(params))).encode(),
        headers={"Authorization": "Bearer " + key},
    )
    with urllib.request.urlopen(req, timeout=15) as response:
        result = json.load(response)
    if result.get("livemode") is not False:
        raise RuntimeError("Wrong Stripe environment")
    return result


ORIGIN = "https://shopthebuild-build-staging.onrender.com"
ROOT = Path(__file__).parent
# Isolated synthetic registry. Never infer compatibility from a customer-supplied model.
DEMO = vehicle_key("VIC", "STBTEST")
IDENTITY = dict(
    make="Demo",
    model="Tourer",
    engine="2L",
    body="sedan",
    year=2020,
    emissions="Euro 6",
)
PARTS = [
    dict(
        IDENTITY,
        id="demo-filter",
        name="Demo intake filter",
        years=[2020],
        reviewed=True,
        market="AU",
        currency="aud",
        price_cents=7500,
        source_url="https://example.invalid/demo-filter",
    )
]


def resolve(vehicle):
    if vehicle != DEMO:
        raise ValueError("Unsupported vehicle")
    return IDENTITY


def catalogue(identity):
    return verified_parts(identity, PARTS)


def make_app(
    path,
    *,
    create=stripe_create,
    get=stripe_get,
    verifier=None,
    generator=generate_build,
):
    sessions, garage = Sessions(path), Garage(path)
    orders, subs = Orders(path), Subscriptions(path)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute(
            """CREATE TABLE IF NOT EXISTS staging_checkouts(
            oid TEXT PRIMARY KEY REFERENCES build_orders(id), sid TEXT UNIQUE NOT NULL,
            mode TEXT NOT NULL, budget INTEGER NOT NULL, verified INTEGER NOT NULL DEFAULT 0)"""
        )

    def checkout(account, vehicle, body):
        mode, budget, offer = body["mode"], body["budget_cents"], body["offer"]
        if vehicle != DEMO:
            return None
        request = build_request(mode, vehicle, resolve(vehicle), budget)
        if not advisor_input(request, catalogue(IDENTITY))["parts"]:
            return None
        amount = {"single": 110, "monthly": 500}[offer]
        if generator is generate_build and not configured():
            raise RuntimeError("Generation unavailable")
        price = identifier(
            os.getenv("STRIPE_BUILD_" + offer.upper() + "_PRICE_ID"), "price_"
        )
        data = get("prices/" + price)
        recurring = data.get("recurring") or {}
        monthly = offer == "monthly"
        if not (
            data.get("id") == price
            and data.get("active") is True
            and data.get("livemode") is False
            and data.get("currency") == "aud"
            and data.get("unit_amount") == amount
            and data.get("type") == ("recurring" if monthly else "one_time")
            and (
                not monthly
                or (
                    recurring.get("interval") == "month"
                    and recurring.get("interval_count") == 1
                )
            )
        ):
            raise RuntimeError("Invalid sandbox price")

        def register(**params):
            result = create(**params)
            sid = identifier(result["id"], "cs_test_")
            if result.get("livemode") is not False or not result["url"].startswith(
                "https://checkout.stripe.com/"
            ):
                raise RuntimeError("Invalid session")
            with closing(sqlite3.connect(path)) as db, db:
                db.execute(
                    "INSERT INTO staging_checkouts(oid,sid,mode,budget) VALUES(?,?,?,?)",
                    (params["client_reference_id"], sid, mode, budget),
                )
            return result

        return start_checkout(
            account=account,
            vehicle=vehicle,
            offer=offer,
            orders=orders,
            stripe_create=register,
            site_origin=ORIGIN,
            sandbox=True,
        )

    def verify(account, order_id, session_id):
        with closing(sqlite3.connect(path)) as db:
            row = db.execute(
                """SELECT mode,budget FROM staging_checkouts JOIN build_orders ON oid=id
                                WHERE account=? AND oid=? AND sid=?""",
                (account, order_id, session_id),
            ).fetchone()
        if not row:
            raise PermissionError()
        result = reconcile(
            path=path,
            account=account,
            order_id=order_id,
            session_id=session_id,
            orders=orders,
            subscriptions=subs,
            get=get,
        )
        with closing(sqlite3.connect(path)) as db, db:
            db.execute(
                "UPDATE staging_checkouts SET verified=1 WHERE oid=?", (order_id,)
            )
        return dict(result, mode=row[0], budget_cents=row[1])

    def report(*, account, vehicle, mode, budget_cents, order_id):
        with closing(sqlite3.connect(path)) as db:
            row = db.execute(
                """SELECT sid,offer,mode,budget FROM staging_checkouts JOIN build_orders ON oid=id
                WHERE account=? AND oid=? AND verified=1""",
                (account, order_id),
            ).fetchone()
        if not row or vehicle != DEMO:
            raise PermissionError()
        if row[1] == "monthly":
            verify(account, order_id, row[0])
            order_id = None
        elif row[2:] != (mode, budget_cents):
            raise PermissionError()
        return create_report(
            path=path,
            account=account,
            vehicle=vehicle,
            mode=mode,
            budget_cents=budget_cents,
            order_id=order_id,
            subscription_id=None,
            subscriptions=subs,
            garage=garage,
            resolve_vehicle=resolve,
            verified_catalogue=catalogue,
            generator=generator,
        )

    def webhook(env):
        n = int(env.get("CONTENT_LENGTH") or 0)
        if not 0 < n <= 1048576:
            raise ValueError()
        event = verified_event(
            env["wsgi.input"].read(n),
            env.get("HTTP_STRIPE_SIGNATURE", ""),
            os.getenv("STRIPE_TEST_WEBHOOK_SECRET"),
        )
        if event.get("livemode") is not False:
            raise ValueError()
        obj = event["data"]["object"]
        kind = event["type"]
        if kind in (
            "checkout.session.completed",
            "checkout.session.async_payment_succeeded",
        ):
            field, value = "sid", obj["id"]
        elif kind in ("customer.subscription.updated", "customer.subscription.deleted"):
            field, value = "oid", obj.get("metadata", {}).get("order_id")
        elif kind == "invoice.paid":
            details = (
                (obj.get("parent") or {}).get("subscription_details")
                or obj.get("subscription_details")
                or {}
            )
            field, value = "oid", (details.get("metadata") or {}).get("order_id")
        else:
            return
        with closing(sqlite3.connect(path)) as db:
            row = db.execute(
                "SELECT account,oid,sid FROM staging_checkouts JOIN build_orders ON oid=id WHERE "
                + field
                + "=?",
                (value,),
            ).fetchone()
        if row:
            try:
                verify(*row)
            except PermissionError:
                # Inactive or unpaid. No access is issued on this path.
                return

    def respond(start, status, body, mime="application/json", extra=()):
        start(
            status,
            [
                ("Content-Type", mime),
                ("Cache-Control", "no-store"),
                ("Referrer-Policy", "no-referrer"),
                ("X-Frame-Options", "DENY"),
                *extra,
            ],
        )
        return [body]

    def static(env, start):
        name = env.get("PATH_INFO")
        if name in ("/", "/google-signin.js", "/staging.js"):
            file = "staging.html" if name == "/" else name[1:]
            return respond(
                start,
                "200 OK",
                (ROOT / "frontend" / file).read_bytes(),
                "text/html; charset=utf-8" if name == "/" else "text/javascript",
            )
        if name == "/health":
            return respond(start, "200 OK", b'{"environment":"test"}')
        return respond(start, "404 Not Found", b"{}")

    app = build_routes(
        static,
        sessions=sessions,
        garage=garage,
        orders=orders,
        stripe_create=create,
        origin=ORIGIN,
        report_service=report,
        payment_reconcile=verify,
        sandbox=True,
        checkout_service=checkout,
    )
    login = login_routes(
        app,
        challenges=LoginChallenges(path),
        sessions=sessions,
        origin=ORIGIN,
        verifier=verifier,
    )

    def dispatch(env, start):
        route = env.get("PATH_INFO")
        method = env.get("REQUEST_METHOD")
        if route == "/api/build/webhook" and method == "POST":
            try:
                webhook(env)
            except (ValueError, KeyError, TypeError, AttributeError):
                return respond(start, "400 Bad Request", b"{}")
            except Exception:
                return respond(start, "503 Service Unavailable", b"{}")
            return respond(start, "200 OK", b"{}")
        if route in ("/api/build/access", "/api/build/logout"):
            cookie = SimpleCookie(env.get("HTTP_COOKIE", "")).get("__Host-stb_session")
            account = sessions.account(cookie.value) if cookie else None
            if not account:
                return respond(
                    start, "401 Unauthorized", b'{"error":"Sign in required"}'
                )
            if (
                route.endswith("/logout")
                and method == "POST"
                and env.get("HTTP_ORIGIN") == ORIGIN
            ):
                sessions.revoke(cookie.value)
                return respond(
                    start,
                    "200 OK",
                    b"{}",
                    extra=[("Set-Cookie", sessions.cookie("") + "; Max-Age=0")],
                )
            if route.endswith("/access") and method == "GET":
                with closing(sqlite3.connect(path)) as db:
                    db.row_factory = sqlite3.Row
                    rows = db.execute(
                        """SELECT oid AS order_id,offer,mode,budget AS budget_cents
                        FROM staging_checkouts JOIN build_orders ON oid=id
                        WHERE account=? AND verified=1 AND consumed=0""",
                        (account,),
                    ).fetchall()
                return respond(
                    start, "200 OK", json.dumps(list(map(dict, rows))).encode()
                )
            return respond(start, "403 Forbidden", b"{}")
        return login(env, start)

    return dispatch


def configured():
    return bool(
        os.getenv("STRIPE_TEST_SECRET_KEY", "").startswith(("sk_test_", "rk_test_"))
        and os.getenv("AI_BUILD_ENABLED") == "true"
        and all(os.getenv(name) for name in (
            "GOOGLE_CLIENT_ID", "STRIPE_TEST_WEBHOOK_SECRET",
            "STRIPE_BUILD_SINGLE_PRICE_ID", "STRIPE_BUILD_MONTHLY_PRICE_ID",
            "AI_BUILD_MODEL", "OPENAI_API_KEY",
        ))
    )


def staging_path():
    root = Path("/var/data")
    path = Path(os.getenv("BUILD_DB_PATH", "/var/data/build-staging.sqlite"))
    if path.resolve().parent != root or path.is_symlink():
        raise RuntimeError("Invalid staging storage path")
    # Linux bind mounts may share a device number with their parent.
    if not os.path.ismount(root):
        mounts = Path("/proc/self/mountinfo").read_text().splitlines()
        if not any(line.split()[4] == str(root) for line in mounts):
            raise RuntimeError("Mount the dedicated staging disk at /var/data")
    return str(path)


@lru_cache(maxsize=1)
def application_factory():
    return make_app(staging_path())


def application(env, start):
    """Render's existing Gunicorn target. Never fall back to ephemeral storage."""
    app = application_factory()
    if env.get("PATH_INFO") == "/health":
        with closing(sqlite3.connect(staging_path())) as db, db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("SELECT id FROM staging_checkouts JOIN build_orders ON oid=id LIMIT 1")
        start("200 OK", [("Content-Type","application/json"), ("Cache-Control","no-store")])
        return [json.dumps(dict(environment="test", storage="mounted", version="garage-v1",
                                checkout_configured=configured())).encode()]
    return app(env,start)
