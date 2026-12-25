"""Stripe checkout parameters. No live calls; server must supply verified account and vehicle."""
import os
from ai_build_policy import SINGLE_BUILD_CENTS, MONTHLY_BUILD_CENTS

def checkout_params(account_id, vehicle, offer, order_id):
    if not account_id or not order_id:
        raise ValueError("Verified account and order required")
    if offer not in ("single","monthly"):
        raise ValueError("Unknown offer")
    monthly=offer=="monthly"
    metadata={"order_id":str(order_id)}
    price={"currency":"aud","unit_amount":MONTHLY_BUILD_CENTS if monthly else SINGLE_BUILD_CENTS,
           "product_data":{"name":"ShopTheBuild monthly single-vehicle builds" if monthly else "ShopTheBuild single build report"}}
    if monthly:
        price["recurring"]={"interval":"month"}
    params={"mode":"subscription" if monthly else "payment","line_items":[{"price_data":price,"quantity":1}],
            "client_reference_id":str(order_id),"metadata":metadata}
    configured=os.getenv("STRIPE_BUILD_MONTHLY_PRICE_ID" if monthly else "STRIPE_BUILD_SINGLE_PRICE_ID")
    if configured:
        if not configured.startswith("price_"):
            raise ValueError("Invalid configured Stripe price")
        params["line_items"]=[{"price":configured,"quantity":1}]
    if monthly:
        params["subscription_data"]={"metadata":metadata}
    else:
        params["payment_intent_data"]={"metadata":metadata}
    # Persist order_id, account_id and vehicle together server-side before checkout.
    # Grant access only after verified Stripe webhook and matching stored order.
    if not vehicle.state or not vehicle.plate:
        raise ValueError("Vehicle binding required")
    return params
