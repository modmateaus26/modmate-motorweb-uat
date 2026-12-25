"""Persistent My Garage storage. Account IDs must come from authenticated server sessions."""
import json
import sqlite3
from build_database import connect
import time
import uuid
from contextlib import closing

class Garage:
    def __init__(self, path):
        self.path = path
        with closing(connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS garage_builds (
                id TEXT PRIMARY KEY, account_id TEXT NOT NULL, state TEXT NOT NULL,
                plate TEXT NOT NULL, vin TEXT NOT NULL, report TEXT NOT NULL,
                created_at INTEGER NOT NULL)""")
            db.execute("CREATE INDEX IF NOT EXISTS garage_owner ON garage_builds(account_id, created_at)")
    def save(self, account_id, vehicle, report):
        if not account_id:
            raise PermissionError("Authentication required")
        build_id = uuid.uuid4().hex
        with closing(connect(self.path)) as db, db:
            db.execute("INSERT INTO garage_builds VALUES (?,?,?,?,?,?,?)",
                (build_id,account_id,vehicle.state,vehicle.plate,vehicle.vin,
                 json.dumps(report),int(time.time())))
        return build_id
    def list(self, account_id):
        if not account_id:
            raise PermissionError("Authentication required")
        with closing(connect(self.path)) as db:
            rows=db.execute("SELECT id,state,plate,vin,report,created_at FROM garage_builds WHERE account_id=? ORDER BY created_at DESC,id",
                            (account_id,)).fetchall()
        return [dict(id=r[0],state=r[1],plate=r[2],vin=r[3],report=json.loads(r[4]),created_at=r[5]) for r in rows]
    def delete(self, account_id, build_id):
        if not account_id:
            raise PermissionError("Authentication required")
        with closing(connect(self.path)) as db, db:
            return db.execute("DELETE FROM garage_builds WHERE account_id=? AND id=?",
                              (account_id,build_id)).rowcount == 1
