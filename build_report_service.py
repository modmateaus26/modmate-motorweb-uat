"""Report orchestration with server-resolved vehicle and fitment records."""
from build_database import connect
import time
from contextlib import closing
from ai_build_policy import build_request, vehicle_key, same_vehicle
from ai_build_engine import generate_build
from paid_report_store import save_paid_report

def create_report(*, path, account, vehicle, mode, budget_cents, order_id, subscription_id, subscriptions, garage, resolve_vehicle, verified_catalogue, generator=generate_build):
    if not account:
        raise PermissionError("Sign in required")
    if not order_id and not subscription_id:
        subscription_id=subscriptions.find_active(account,vehicle,int(time.time()))
    if subscription_id:
        if not subscriptions.allows(subscription_id,account,vehicle,int(time.time())):
            raise PermissionError("Active vehicle subscription required")
    else:
        with closing(connect(path)) as db:
            row=db.execute("SELECT state,plate,vin FROM build_orders WHERE id=? AND account=? AND offer='single' AND payment_id IS NOT NULL AND consumed=0",(order_id,account)).fetchone()
        if not row or not same_vehicle(vehicle_key(*row),vehicle):
            raise PermissionError("Paid report required")
    identity=resolve_vehicle(vehicle)
    request=build_request(mode,vehicle,identity,budget_cents)
    parts=verified_catalogue(identity)
    if not parts:
        raise ValueError("No verified parts available for this vehicle")
    report=generator(request,parts)
    if not report.get("parts"):
        raise ValueError("No suitable build available")
    if subscription_id:
        if not subscriptions.allows(subscription_id,account,vehicle,int(time.time())):
            raise PermissionError("Subscription expired")
        build_id=garage.save(account,vehicle,report)
    else:
        build_id=save_paid_report(path,order_id,account,vehicle,report)
    return {"build_id":build_id,"report":report}
