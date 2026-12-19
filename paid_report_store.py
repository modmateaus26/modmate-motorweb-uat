"""Atomically redeem a paid single report and save its result to My Garage.
Generation happens before redemption; concurrent requests cannot redeem twice.
"""
from build_database import connect
import json
import time
import uuid
from contextlib import closing
from ai_build_policy import vehicle_key, same_vehicle

def save_paid_report(path, order_id, account, vehicle, report):
    if not account or not order_id:
        raise PermissionError("Paid order required")
    payload=json.dumps(report)
    with closing(connect(path)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        row=db.execute("SELECT state,plate,vin FROM build_orders WHERE id=? AND account=? AND offer='single' AND payment_id IS NOT NULL AND consumed=0",(order_id,account)).fetchone()
        if not row or not same_vehicle(vehicle_key(*row),vehicle):
            raise PermissionError("Order unavailable for this vehicle")
        build_id=uuid.uuid4().hex
        db.execute("INSERT INTO garage_builds VALUES (?,?,?,?,?,?,?)",(build_id,account,vehicle.state,vehicle.plate,vehicle.vin,payload,int(time.time())))
        db.execute("UPDATE build_orders SET consumed=1 WHERE id=?",(order_id,))
        return build_id
