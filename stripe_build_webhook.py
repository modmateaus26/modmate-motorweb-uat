"""Verify Stripe webhook signatures before accepting single-report payment events."""
import hashlib
import hmac
import json
import time

def verified_event(raw, signature, secret, now=None):
    if not secret or not isinstance(raw,bytes) or len(raw)>1048576:
        raise ValueError("Invalid webhook")
    fields=[x.split("=",1) for x in signature.split(",") if "=" in x]
    timestamps=[v for k,v in fields if k=="t"]
    if len(timestamps)!=1:
        raise ValueError("Invalid timestamp")
    timestamp=int(timestamps[0])
    if abs((time.time() if now is None else now)-timestamp)>300:
        raise ValueError("Expired signature")
    digest=hmac.new(secret.encode(),timestamps[0].encode()+b"."+raw,hashlib.sha256).hexdigest()
    if not any(hmac.compare_digest(digest,v) for k,v in fields if k=="v1"):
        raise ValueError("Invalid signature")
    return json.loads(raw)

def handle_single(raw,signature,secret,orders,*,live=False,now=None):
    event=verified_event(raw,signature,secret,now)
    if event.get("livemode") is not live:
        raise ValueError("Wrong Stripe environment")
    if event.get("type")!="payment_intent.succeeded":
        return False
    p=event["data"]["object"]
    if p.get("status")!="succeeded" or p.get("livemode") is not live:
        return False
    return orders.mark_paid(p.get("metadata",{}).get("order_id"),p.get("id"),p.get("amount_received"),p.get("currency"))
