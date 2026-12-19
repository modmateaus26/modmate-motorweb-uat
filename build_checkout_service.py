"""Server-side checkout orchestration; transport is injected for testability."""
from stripe_build_checkout import checkout_params

def start_checkout(*, account, vehicle, offer, orders, stripe_create, site_origin):
    if not account:
        raise PermissionError("Sign in before checkout")
    if site_origin not in ("https://www.shopthebuild.com.au","https://shopthebuild.com.au"):
        raise ValueError("Unapproved return origin")
    order_id=orders.create(account,vehicle,offer)
    params=checkout_params(account,vehicle,offer,order_id)
    params["success_url"]=site_origin+"/?checkout=success"
    params["cancel_url"]=site_origin+"/?checkout=cancelled"
    session=stripe_create(**params)
    return {"order_id":order_id,"checkout_url":session["url"]}
