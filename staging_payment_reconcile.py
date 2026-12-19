"""Staging-only reconciliation; never trust browser payment status."""
import os
import json
import re
import sqlite3
import time
import urllib.request
from contextlib import closing
from ai_build_policy import vehicle_key

def stripe_get(path):
    key = os.environ.get("STRIPE_TEST_SECRET_KEY", "")
    if not key.startswith(("sk_test_", "rk_test_")):
        raise RuntimeError("Sandbox credentials required")
    req = urllib.request.Request("https://api.stripe.com/v1/" + path,
                                 headers={"Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=15) as response:
        return json.load(response)

def identifier(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"[A-Za-z0-9_]+", value):
        raise ValueError("Invalid Stripe identifier")
    return value

def reconcile(*, path, account, order_id, session_id, orders, subscriptions, get=stripe_get):
    if not account:
        raise PermissionError("Sign in required")
    with closing(sqlite3.connect(path)) as db:
        row = db.execute("SELECT state,plate,vin,offer,amount FROM build_orders WHERE id=? AND account=?", (order_id, account)).fetchone()
    if not row:
        raise PermissionError("Order not owned by account")
    state, plate, vin, offer, amount = row
    if (offer, amount) not in (("single", 110), ("monthly", 500)):
        raise ValueError("Invalid offer")
    sid = identifier(session_id, "cs_test_")
    session = get("checkout/sessions/" + sid)
    mode = "payment" if offer == "single" else "subscription"
    if not (session.get("id") == sid and session.get("livemode") is False
            and session.get("status") == "complete" and session.get("payment_status") == "paid"
            and session.get("mode") == mode and session.get("currency") == "aud"
            and session.get("amount_total") == amount
            and session.get("client_reference_id") == order_id
            and session.get("metadata", {}).get("order_id") == order_id):
        raise PermissionError("Checkout not verified")
    items = get("checkout/sessions/" + sid + "/line_items")
    lines = items.get("data", [])
    expected = os.environ["STRIPE_BUILD_" + offer.upper() + "_PRICE_ID"]
    if items.get("has_more") or len(lines) != 1 or lines[0].get("quantity") != 1 or lines[0].get("price", {}).get("id") != expected:
        raise PermissionError("Wrong checkout price")
    if offer == "single":
        payment = identifier(session.get("payment_intent"), "pi_")
        if not orders.mark_paid(order_id, payment, amount, "aud"):
            raise PermissionError("Payment already bound or invalid")
        return {"offer": offer, "verified": True}
    sub_id = identifier(session.get("subscription"), "sub_")
    sub = get("subscriptions/" + sub_id)
    if not (sub.get("id") == sub_id and sub.get("livemode") is False
            and sub.get("metadata", {}).get("order_id") == order_id):
        raise PermissionError("Subscription mismatch")
    if sub.get("status") != "active":
        if sub.get("status") == "canceled":
            subscriptions.cancel(sub_id, immediate=True)
        raise PermissionError("Subscription not active")
    items = sub.get("items", {})
    lines = items.get("data", [])
    if items.get("has_more") or len(lines) != 1 or lines[0].get("price", {}).get("id") != expected or lines[0].get("quantity") != 1:
        raise PermissionError("Wrong subscription price")
    invoice = get("invoices/" + identifier(sub.get("latest_invoice"), "in_"))
    if invoice.get("livemode") is not False or invoice.get("status") != "paid" or invoice.get("currency") != "aud" or invoice.get("amount_paid") != amount:
        raise PermissionError("Subscription invoice not paid")
    until = lines[0].get("current_period_end", sub.get("current_period_end"))
    if type(until) is not int or until <= int(time.time()):
        raise PermissionError("Subscription period expired")
    vehicle = vehicle_key(state, plate, vin)
    subscriptions.bind(sub_id, account, vehicle)
    # Apply a fresh Stripe snapshot, including rescinded end-of-period cancellations.
    status = "cancel_at_period_end" if sub.get("cancel_at_period_end") else "active"
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("""UPDATE build_subscriptions SET paid_until=?,status=?
                      WHERE id=? AND account=? AND status!='cancelled' AND paid_until<=?""",
                   (until,status,sub_id,account,until))
    if not subscriptions.allows(sub_id, account, vehicle, int(time.time())):
        raise PermissionError("Subscription access unavailable")
    return {"offer": offer, "verified": True, "paid_until": until}
