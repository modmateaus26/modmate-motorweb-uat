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
  docker network rm "$name" >/dev/null || true
}
trap cleanup EXIT
docker run --rm --name "$name" --network "$name" --tmpfs /var/lib/postgresql/data -e POSTGRES_PASSWORD -d postgres:17-alpine >/dev/null
for i in {1..30}; do
  if docker exec "$name" pg_isready -U postgres -h 127.0.0.1 >/dev/null; then break; fi
  sleep 1
done
docker exec "$name" createdb -U postgres synthetic
docker exec "$name" createdb -U postgres restored
probe() {
  docker run --rm -i --network "$name" -e POSTGRES_PASSWORD -e DB_HOST="$name" -e DB_NAME="$1" \
    --entrypoint python "$image" - < <(cat tests/test_commercial.py; cat <<'PY'
import os,sys
sys.path.insert(0,'tests')
from ai_build_policy import vehicle_key
env=os.environ
env['BUILD_SALES_OPEN']='true'
s=fixture('postgresql://postgres:'+env['POSTGRES_PASSWORD']+'@'+env['DB_HOST']+'/'+env['DB_NAME'])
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
