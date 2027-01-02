"""Server-side checkout orchestration; transport is injected for testability."""
from stripe_build_checkout import checkout_params

def start_checkout(*, account, vehicle, offer, orders, stripe_create, site_origin, sandbox=False, eligibility=None):
    if not account:
        raise PermissionError("Sign in before checkout")
    if site_origin not in (("https://shopthebuild-build-staging.onrender.com",) if sandbox else ("https://www.shopthebuild.com.au","https://shopthebuild.com.au")):
        raise ValueError("Unapproved return origin")
    # Staging account checkout must fail closed before creating an order or contacting Stripe.
    if sandbox and (eligibility is None or eligibility(vehicle) is not True):
        raise ValueError("No verified report available for this vehicle")
    order_id=orders.create(account,vehicle,offer)
    params=checkout_params(account,vehicle,offer,order_id)
    params["success_url"]=site_origin+"/?checkout=success"
    if sandbox:
        params["success_url"]=site_origin+"/?checkout=success&order_id="+order_id+"&session_id={CHECKOUT_SESSION_ID}"
    params["cancel_url"]=site_origin+"/?checkout=cancelled"
    session=stripe_create(**params)
    return {"order_id":order_id,"checkout_url":session["url"]}
