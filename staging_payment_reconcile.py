"""Staging-only reconciliation; never trust browser payment status."""
import os
import json
import re
import sqlite3
from build_database import connect
import time
import urllib.request
from contextlib import closing
from ai_build_policy import vehicle_key, SINGLE_BUILD_CENTS, MONTHLY_BUILD_CENTS

def stripe_get(path):
    key = os.environ.get("STRIPE_TEST_SECRET_KEY", "")
    if not key.startswith(("sk_test_", "rk_test_")):
        raise RuntimeError("Sandbox credentials required")
    req = urllib.request.Request("https://api.stripe.com/v1/" + path,
                                 headers={"Authorization": "Bearer " + key})
    with urllib.request.urlopen(req, timeout=15) as response:
        raw = response.read(262145)
        if len(raw) > 262144:
            raise ValueError("Oversized checkout response")
        return json.loads(raw)

def identifier(value, prefix):
    if not isinstance(value, str) or not re.fullmatch(prefix + r"[A-Za-z0-9_]+", value):
        raise ValueError("Invalid Stripe identifier")
    return value

def verified_line(items, expected):
    if not isinstance(items, dict) or items.get("has_more", False) is not False:
        raise PermissionError("Incomplete price details")
    lines = items.get("data")
    if not isinstance(lines, list) or len(lines) != 1 or not isinstance(lines[0], dict):
        raise PermissionError("One checkout item required")
    line = lines[0]
    price = line.get("price")
    if not (type(line.get("quantity")) is int and line["quantity"] == 1
            and isinstance(price, dict) and price.get("id") == expected):
        raise PermissionError("Wrong item or price")
    return line


def reconcile(*, path, account, order_id, session_id, orders, subscriptions, get=stripe_get):
    if not account:
        raise PermissionError("Sign in required")
    with closing(connect(path)) as db:
        row = db.execute("SELECT state,plate,vin,offer,amount FROM build_orders WHERE id=? AND account=?", (order_id, account)).fetchone()
    if not row:
        raise PermissionError("Order not owned by account")
    state, plate, vin, offer, amount = row
    if (offer, amount) not in (("single", SINGLE_BUILD_CENTS), ("monthly", MONTHLY_BUILD_CENTS)):
        raise ValueError("Invalid offer")
    sid = identifier(session_id, "cs_test_")
    session = get("checkout/sessions/" + sid)
    mode = "payment" if offer == "single" else "subscription"
    if not (isinstance(session, dict) and type(session.get("amount_total")) is int and session.get("id") == sid and session.get("livemode") is False
            and session.get("status") == "complete" and session.get("payment_status") == "paid"
            and session.get("mode") == mode and session.get("currency") == "aud"
            and session.get("amount_total") == amount
            and session.get("client_reference_id") == order_id
            and session.get("metadata", {}).get("order_id") == order_id):
        raise PermissionError("Checkout not verified")
    items = get("checkout/sessions/" + sid + "/line_items")
    expected = identifier(os.getenv("STRIPE_BUILD_" + offer.upper() + "_PRICE_ID"), "price_")
    verified_line(items, expected)
    if offer == "single":
        payment = identifier(session.get("payment_intent"), "pi_")
        if not orders.mark_paid(order_id, payment, amount, "aud"):
            raise PermissionError("Payment already bound or invalid")
        return {"offer": offer, "verified": True}
    sub_id = identifier(session.get("subscription"), "sub_")
    sub = get("subscriptions/" + sub_id)
    if not (sub.get("id") == sub_id and sub.get("livemode") is False
            and sub.get("status") == "active" and sub.get("metadata", {}).get("order_id") == order_id):
        raise PermissionError("Subscription not active")
    line = verified_line(sub.get("items"), expected)
    invoice_id = identifier(sub.get("latest_invoice"), "in_")
    invoice = get("invoices/" + invoice_id)
    if invoice.get("id") != invoice_id or type(invoice.get("amount_paid")) is not int:
        raise PermissionError("Invoice mismatch")
    if invoice.get("livemode") is not False or invoice.get("status") != "paid" or invoice.get("currency") != "aud" or invoice.get("amount_paid") != amount:
        raise PermissionError("Subscription invoice not paid")
    until = line.get("current_period_end", sub.get("current_period_end"))
    if type(until) is not int or until <= int(time.time()):
        raise PermissionError("Subscription period expired")
    vehicle = vehicle_key(state, plate, vin)
    subscriptions.bind(sub_id, account, vehicle)
    subscriptions.renew(sub_id, until)
    if sub.get("cancel_at_period_end"):
        subscriptions.cancel(sub_id)
    if not subscriptions.allows(sub_id, account, vehicle, int(time.time())):
        raise PermissionError("Subscription access unavailable")
    return {"offer": offer, "verified": True, "paid_until": until}
