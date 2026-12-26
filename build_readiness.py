"""One read-only check on worker startup. No vehicle, order or account data."""
from pathlib import Path
import threading


def check(url, connect):
    with connect(url, sslmode='verify-full', sslrootcert=str(Path(__file__).with_name('build-db-ca.pem')),
                 connect_timeout=5, options='-c statement_timeout=3000 -c search_path=stb_builds') as db:
        db.execute('SET TRANSACTION READ ONLY')
        role, encrypted, allowed = db.execute("""
            SELECT current_user, ssl, current_schema() = 'stb_builds'
                AND has_schema_privilege(current_user, current_schema(), 'CREATE')
            FROM pg_stat_ssl WHERE pid=pg_backend_pid()
        """).fetchone()
        if not encrypted or role != 'stb_builds':
            return 'unexpected_connection'
        return 'ready' if allowed else 'schema_access_required'


def start(url):
    state = {'status':'starting'}
    def run():
        try:
            import psycopg
            status = check(url, psycopg.connect)
        except Exception:
            status = 'connection_failed'
        state['status'] = status
        print('ShopTheBuild database readiness',status,flush=True)
    threading.Thread(target=run,daemon=True).start()
    return state
