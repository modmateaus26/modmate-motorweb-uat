"""Vehicle-bound subscription storage. Only verified Stripe billing handlers may update it."""
import sqlite3
from contextlib import closing
from ai_build_policy import Subscription, vehicle_key, subscription_allows

class Subscriptions:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS build_subscriptions (
                id TEXT PRIMARY KEY, account TEXT NOT NULL, state TEXT NOT NULL,
                plate TEXT NOT NULL, vin TEXT NOT NULL, paid_until INTEGER NOT NULL,
                status TEXT NOT NULL)""")
    def bind(self,subscription_id,account,vehicle):
        if not subscription_id or not account:
            raise ValueError("Verified subscription and account required")
        v=vehicle_key(vehicle.state,vehicle.plate,vehicle.vin)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT OR IGNORE INTO build_subscriptions VALUES(?,?,?,?,?,0,'pending')",
                       (subscription_id,account,v.state,v.plate,v.vin))
            r=db.execute("SELECT account,state,plate,vin FROM build_subscriptions WHERE id=?",(subscription_id,)).fetchone()
            if r!=(account,v.state,v.plate,v.vin):
                raise PermissionError("Subscription vehicle binding cannot change")
    def renew(self,subscription_id,paid_until):
        if type(paid_until) is not int or paid_until<=0:
            raise ValueError("Invalid paid period")
        with closing(sqlite3.connect(self.path)) as db, db:
            return db.execute("UPDATE build_subscriptions SET paid_until=?,status='active' WHERE id=? AND paid_until<? AND status IN ('pending','active')",
                              (paid_until,subscription_id,paid_until)).rowcount==1
    def cancel(self,subscription_id,immediate=False):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE build_subscriptions SET status=? WHERE id=? AND status!='cancelled'",
                       ("cancelled" if immediate else "cancel_at_period_end",subscription_id))
    def allows(self,subscription_id,account,vehicle,now):
        with closing(sqlite3.connect(self.path)) as db:
            r=db.execute("SELECT account,state,plate,vin,paid_until,status FROM build_subscriptions WHERE id=?",(subscription_id,)).fetchone()
        return bool(r and subscription_allows(Subscription(r[0],vehicle_key(*r[1:4]),r[4],r[5]),account,vehicle,now))

    def find_active(self,account,vehicle,now):
        with closing(sqlite3.connect(self.path)) as db:
            rows=db.execute("SELECT id,account,state,plate,vin,paid_until,status FROM build_subscriptions WHERE account=? AND state=? AND plate=? AND paid_until>? ORDER BY paid_until DESC",(account,vehicle.state,vehicle.plate,now)).fetchall()
        for r in rows:
            if subscription_allows(Subscription(r[1],vehicle_key(*r[2:5]),r[5],r[6]),account,vehicle,now):
                return r[0]
        return None
