"""Database adapter for the build storage modules; SQLite remains available for local tests."""
import sqlite3
import os
from pathlib import Path

def connect(path):
    if path.startswith(("postgres://", "postgresql://")):
        import psycopg
        tls = {}
        if path == os.getenv("BUILD_DATABASE_URL"):
            tls = dict(sslmode="verify-full", options="-c search_path=stb_builds",
                       sslrootcert=str(Path(__file__).with_name("build-db-ca.pem")))
        return PostgresConnection(psycopg.connect(path, connect_timeout=10, **tls))
    return sqlite3.connect(path)

class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection
    def __enter__(self):
        self.connection.__enter__()
        return self
    def __exit__(self, *args):
        return self.connection.__exit__(*args)
    def close(self):
        self.connection.close()
    def execute(self, sql, params=()):
        import psycopg
        if sql == "BEGIN IMMEDIATE":
            sql = "LOCK TABLE build_orders IN SHARE ROW EXCLUSIVE MODE"
        if sql.startswith("INSERT OR IGNORE INTO "):
            sql = sql.replace("INSERT OR IGNORE INTO ", "INSERT INTO ", 1) + " ON CONFLICT DO NOTHING"
        if sql.lstrip().startswith("CREATE TABLE"):
            sql = sql.replace(" INTEGER", " BIGINT")
        try:
            return self.connection.execute(sql.replace("?", "%s"), params)
        except psycopg.IntegrityError as exc:
            self.connection.rollback()
            raise sqlite3.IntegrityError("Database constraint violation") from exc
