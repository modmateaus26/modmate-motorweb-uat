"""Persistent payment orders. Only trusted, verified Stripe events may call mark_paid."""
import sqlite3
from build_database import connect
import uuid
from contextlib import closing
from ai_build_policy import SINGLE_BUILD_CENTS, MONTHLY_BUILD_CENTS, vehicle_key, same_vehicle

class Orders:
    def __init__(self,path):
        self.path=path
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS build_orders (
            id TEXT PRIMARY KEY, account TEXT NOT NULL, state TEXT NOT NULL, plate TEXT NOT NULL,
            vin TEXT NOT NULL, offer TEXT NOT NULL, amount INTEGER NOT NULL,
            payment_id TEXT UNIQUE, consumed INTEGER NOT NULL DEFAULT 0)""")
    def create(self,account,vehicle,offer):
        if not account or offer not in ("single","monthly"):
            raise ValueError("Invalid order")
        v=vehicle_key(vehicle.state,vehicle.plate,vehicle.vin)
        oid=uuid.uuid4().hex
        with closing(connect(self.path)) as db, db:
            db.execute("INSERT INTO build_orders(id,account,state,plate,vin,offer,amount) VALUES(?,?,?,?,?,?,?)",
                       (oid,account,v.state,v.plate,v.vin,offer,SINGLE_BUILD_CENTS if offer=="single" else MONTHLY_BUILD_CENTS))
        return oid
    def mark_paid(self,order_id,payment_id,amount,currency):
        # Single-report payments only. Monthly access requires separate verified renewal logic.
        if not payment_id or currency!="aud" or type(amount) is not int:
            return False
        with closing(connect(self.path)) as db, db:
            try:
                return db.execute("UPDATE build_orders SET payment_id=? WHERE id=? AND offer='single' AND amount=? AND (payment_id IS NULL OR payment_id=?)",
                                  (payment_id,order_id,amount,payment_id)).rowcount==1
            except sqlite3.IntegrityError:
                return False
    def consume(self,order_id,account,vehicle):
        with closing(connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            r=db.execute("SELECT state,plate,vin FROM build_orders WHERE id=? AND account=? AND offer='single' AND payment_id IS NOT NULL AND consumed=0",(order_id,account)).fetchone()
            if not r or not same_vehicle(vehicle_key(*r),vehicle):
                return False
            return db.execute("UPDATE build_orders SET consumed=1 WHERE id=? AND consumed=0",(order_id,)).rowcount==1
