"""Apply a verified monthly invoice to an already bound subscription.
The caller must retrieve the invoice and its subscription from Stripe using server credentials,
normalize the recurring line, and verify that it belongs to the stored checkout order.
"""
from ai_build_policy import MONTHLY_BUILD_CENTS

def apply_monthly_invoice(store, invoice, *, live=False):
    if invoice.get("livemode") is not live or invoice.get("status")!="paid":
        return False
    if invoice.get("currency")!="aud" or invoice.get("amount_paid")!=MONTHLY_BUILD_CENTS:
        return False
    if invoice.get("interval")!="month" or invoice.get("quantity")!=1:
        return False
    if invoice.get("billing_reason") not in ("subscription_create","subscription_cycle"):
        return False
    sid=invoice.get("subscription_id")
    end=invoice.get("period_end")
    if not isinstance(sid,str) or not sid.startswith("sub_") or type(end) is not int or end<=0:
        return False
    return store.renew(sid,end)
