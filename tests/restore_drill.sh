#!/usr/bin/env bash
# Isolated synthetic rehearsal. No production connection strings, credentials or records.
set -euo pipefail
cd "$(dirname "$0")/.."
image=${1:-stb-release-check}
name="stb-drill-$$"
export POSTGRES_PASSWORD
POSTGRES_PASSWORD=$(openssl rand -hex 24)
docker network create --internal "$name" >/dev/null
cleanup() {
  docker stop -t 2 "$name" >/dev/null || true
  if [[ -n "${certdir:-}" ]]; then
    unlink "$certdir/server.key"
    unlink "$certdir/server.crt"
    rmdir "$certdir"
  fi
  docker network rm "$name" >/dev/null || true
}
trap cleanup EXIT
docker run --rm --name "$name" --network "$name" --tmpfs /var/lib/postgresql/data -e POSTGRES_PASSWORD -d postgres:17-alpine >/dev/null
for i in {1..30}; do
  if docker exec "$name" pg_isready -U postgres -h 127.0.0.1 >/dev/null; then break; fi
  sleep 1
done
docker exec "$name" createdb -U postgres synthetic
# Ephemeral test certificate, isolated Docker network and non-admin application role.
certdir=$(mktemp -d)
openssl req -newkey rsa:2048 -nodes -x509 -days 1 -subj "/CN=$name" -addext "subjectAltName=DNS:$name" \
  -keyout "$certdir/server.key" -out "$certdir/server.crt" 2>/dev/null
docker exec -i -u postgres "$name" sh -c "umask 077; cat > /var/lib/postgresql/data/server.key" <"$certdir/server.key"
docker exec -i -u postgres "$name" sh -c "cat > /var/lib/postgresql/data/server.crt" <"$certdir/server.crt"
docker exec "$name" chown postgres:postgres /var/lib/postgresql/data/server.{key,crt}
docker exec "$name" chmod 600 /var/lib/postgresql/data/server.key
docker exec -i "$name" psql -v ON_ERROR_STOP=1 -U postgres <<SQL
ALTER SYSTEM SET ssl = 'on';
SELECT pg_reload_conf();
CREATE ROLE stb_builds LOGIN PASSWORD '$POSTGRES_PASSWORD';
CREATE DATABASE restored;
SQL
docker exec -i "$name" psql -v ON_ERROR_STOP=1 -U postgres -d synthetic <ops/build_schema.sql
probe() {
  docker run --rm -i --network "$name" -e POSTGRES_PASSWORD -e DB_HOST="$name" -e DB_NAME="$1" \
    --entrypoint python "$image" - < <(cat tests/test_commercial.py; cat <<'PY'
import os,sys
sys.path.insert(0,'tests')
from ai_build_policy import vehicle_key
env=os.environ
env['BUILD_SALES_OPEN']='true'
s=fixture('postgresql://stb_builds:'+env['POSTGRES_PASSWORD']+'@'+env['DB_HOST']+'/'+env['DB_NAME'])
if env['DB_NAME']=='synthetic':
    for offer,plate in [('single','FIX123'),('unlimited','FIX456')]:
        order=dict(BODY,offer=offer,plate=plate)
        sid=s.action('owner',order)['url'].split('/')[-1]
        s.ledger.provider.data[sid].update(status='complete',payment_status='paid')
        s.recover('owner')
        s.action('owner',dict(order,action='generate'))
rows=s.ledger.history('owner')
assert len(rows)==2 and {r['access'] for r in rows}=={'used','paid'}
assert all(r['report']['parts_total_cents']==15000 for r in rows)
assert s.ledger.history('other')==[]
if env['DB_NAME']=='restored':
    try: s.action('owner',dict(BODY,action='generate'))
    except PermissionError: pass
    else: raise AssertionError('Single restored incorrectly')
    s.action('owner',dict(BODY,plate='FIX456',action='generate'))
    assert len(s.ledger.history('owner'))==3
    assert not s.ledger.provider.data
print(env['DB_NAME'],'passed')
PY
)
}
probe synthetic
docker exec "$name" pg_dump -U postgres -Fc synthetic | docker exec -i "$name" pg_restore --exit-on-error -U postgres -d restored
probe restored

# Exercise the real container entry point against the restored database.
export BUILD_DATABASE_URL="postgresql://stb_builds:$POSTGRES_PASSWORD@$name/restored"
web="$name-web"
cleanup_web() {
  docker stop -t 2 "$web" >/dev/null || true
  cleanup
}
trap cleanup_web EXIT
docker create --rm --name "$web" --network "$name" -e BUILD_DATABASE_URL \
  -e BUILD_ACCOUNTS_ENABLED=true -e BUILD_SALES_OPEN=false \
  -e AUTH0_DOMAIN=example.auth0.com -e AUTH0_CLIENT_ID=fixture \
  -e AUTH0_CLIENT_SECRET=fixture "$image" >/dev/null
chmod 644 "$certdir/server.crt"
docker cp "$certdir/server.crt" "$web:/app/build-db-ca.pem"
docker start "$web" >/dev/null
docker exec -i "$web" python - <<'PY'
import requests,time
from urllib.parse import urlsplit,parse_qs
base='http://127.0.0.1:8080'
for _ in range(30):
    try:
        if requests.get(base+'/health',timeout=2).json().get('build_database_ready_at_start'):
            break
    except requests.ConnectionError:
        pass
    time.sleep(1)
else:
    raise RuntimeError('API failed readiness')
for route in ('/builds','/builds.css','/builds.js'):
    r=requests.get(base+route,timeout=3)
    assert r.status_code==200 and r.headers.get('Cache-Control')=='no-store',route
assert requests.get(base+'/api/builds',timeout=3).status_code==401
assert requests.post(base+'/api/create-checkout-session',json={},timeout=3).status_code==410
r=requests.get(base+'/login',allow_redirects=False,timeout=3)
assert r.status_code==302
url=urlsplit(r.headers['Location'])
params=parse_qs(url.query)
assert url.hostname=='example.auth0.com' and params['code_challenge_method']==['S256']
assert params['redirect_uri']==['https://api.shopthebuild.com.au/callback']
print('Restored API started, account assets and login redirect passed, sales closed')
PY
