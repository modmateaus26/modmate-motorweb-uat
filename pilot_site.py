"""Same-origin, test-only storefront. No live Stripe or public website fallback."""
import hashlib
import json
import os
from http.cookies import SimpleCookie
from pathlib import Path

from ai_build_policy import vehicle_key, build_request
from paid_report_store import save_paid_report
from pilot_payments import ORIGIN
from pilot_metrics import gain_note
from report_catalogue_adapter import report_catalogue
from stripe_build_webhook import verified_event
from dyno_preview import is_preview_path, preview as dyno_preview

ROOT = Path(__file__).parent
ASSETS = {
    '/': ROOT / 'staging_assets' / 'pilot.html',
    '/pilot.js': ROOT / 'staging_assets' / 'pilot.js',
    '/visual-garage.js': ROOT / 'frontend' / 'visual-garage.js',
    '/workshops.json': ROOT / 'frontend' / 'workshops.json',
    '/brand-lockup.svg': ROOT / 'frontend' / 'brand-lockup.svg',
}
HEADERS = [('Cache-Control','no-store'),('Referrer-Policy','same-origin'),
           ('X-Content-Type-Options','nosniff'),('X-Robots-Tag','noindex'),
           ('Content-Security-Policy',"default-src 'self'; img-src 'self' blob:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")]


def display_report(report):
    # Keep the original purchase record intact, including pre-review reports.
    if any(part.get('part_number') == '33-2300' for part in report.get('parts', [])):
        warning = ('Simulation only. K&N 33-2300 is oiled and outside Victoria’s VSI 8 '
                   'dry-filter provision. Road compliance is unverified. Do not fit for '
                   'road use without authority or engineer confirmation. ')
        return dict(report, notice=warning + report.get('notice', ''))
    return report


def storefront(sessions, garage, payments, resolver, generator):
    def app(env, start):
        url, method = env.get('PATH_INFO'), env.get('REQUEST_METHOD')
        if is_preview_path(url):
            return dyno_preview(env, start)

        def reply(status, value):
            start(status, HEADERS+[('Content-Type','application/json')])
            return [json.dumps(value).encode()]

        def ok(value):
            return reply('200 OK', value)

        try:
            if method == 'GET' and url in ASSETS:
                path = ASSETS[url]
                mime = {'.html':'text/html; charset=utf-8','.js':'text/javascript',
                        '.json':'application/json','.svg':'image/svg+xml'}[path.suffix]
                data = path.read_bytes()
                start('200 OK', HEADERS+[('Content-Type',mime)])
                return [data]
            if url == '/health':
                return ok(dict(status='running',environment='test',checkout='one_time'))
            if method == 'POST' and url == '/stripe-test/webhook':
                secret = os.getenv('STRIPE_TEST_WEBHOOK_SECRET','')
                if not secret.startswith('whsec_'):
                    return reply('503 Service Unavailable',{'error':'Webhook unavailable'})
                n = int(env.get('CONTENT_LENGTH') or 0)
                if not 0 < n <= 1048576:
                    raise ValueError()
                event = verified_event(env['wsgi.input'].read(n),env.get('HTTP_STRIPE_SIGNATURE',''),secret)
                if event.get('livemode') is not False:
                    raise PermissionError()
                if event.get('type') in ('checkout.session.completed','checkout.session.async_payment_succeeded'):
                    session = event['data']['object']
                    if session.get('metadata',{}).get('purpose') == 'pilot_once' and session.get('payment_status') == 'paid':
                        payments.verify(session['id'])
                        print('STB verified test webhook', flush=True)
                if event.get('type') in ('checkout.session.completed', 'checkout.session.async_payment_succeeded',
                                         'checkout.session.expired'):
                    fingerprint = hashlib.sha256(str(event.get('id', '')).encode()).hexdigest()[:16]
                    print('STB signed sandbox receipt', event['type'], fingerprint, flush=True)
                return ok({'received':True})
            token = SimpleCookie(env.get('HTTP_COOKIE','')).get('__Host-stb_session')
            account = sessions.account(token.value) if token else None
            if method == 'GET' and url == '/api/build/session':
                return ok({'account':bool(account)})
            if not account:
                return reply('401 Unauthorized', {'error':'Sign in to continue.'})
            if method == 'GET' and url in ('/account-test','/report-test'):
                start('303 See Other',HEADERS+[('Location','/')])
                return [b'']
            if method == 'GET' and url == '/api/build/garage':
                builds = [dict(plate=row['plate'], report=display_report(row['report'])) for row in garage.list(account)
                          if row['state']=='VIC' and row['plate'] in ('PILOTGT','PILOTGTS') and not row['vin']]
                return ok(dict(builds=builds, purchases=payments.history(account)))
            if method != 'POST' or env.get('HTTP_ORIGIN') != ORIGIN:
                raise PermissionError()
            n = int(env.get('CONTENT_LENGTH') or 0)
            if not 0 < n <= 2048 or env.get('CONTENT_TYPE') != 'application/json':
                raise ValueError()
            body = json.loads(env['wsgi.input'].read(n))
            if url == '/api/build/checkout/verify':
                verified = payments.verify(body['session_id'],account)
                print('STB verified test return', verified['offer'], verified['cents'], flush=True)
                return ok(verified)
            v = vehicle_key(**body['vehicle'])
            if v.state != 'VIC' or v.vin or v.plate not in ('PILOTGT','PILOTGTS'):
                raise ValueError()
            identity = resolver(v)
            parts = report_catalogue(identity, staging_factory_airbox_fixture=True)
            if len(parts) != 1:
                raise ValueError()
            if url == '/api/build/lookup':
                active = payments.recover(account,v)
                return ok(dict(identity=identity,part=parts[0]['name'],cents=parts[0]['price_cents'],
                               access=active[1] if active else None))
            request = build_request(body['mode'], v, identity, body['budget_cents'])
            if request['budget_cents'] < parts[0]['price_cents']:
                return reply('400 Bad Request', {'error':'Budget below the approved part price. No checkout started.'})
            if url == '/api/build/checkout':
                if not payments.throttle('checkout:'+account, 2):
                    return reply('429 Too Many Requests',{'error':'Wait two seconds before retrying checkout.'})
                return ok(payments.checkout(account,v,body['offer']))
            if url == '/api/build/report':
                try:
                    return ok(display_report(fulfill_report(payments, garage, generator, account, v, request, parts)))
                except NoSelection:
                    return reply('422 Unprocessable Entity',{'error':'No suitable recommendation for this goal. Your access is unchanged. Try a different simulation goal without paying again.'})
                except ReportBusy:
                    return reply('429 Too Many Requests',{'error':'Wait ten seconds between reports.'})
            raise PermissionError()
        except PermissionError:
            return reply('403 Forbidden',{'error':'No verified access for this registration. Check your purchases.'})
        except (ValueError, TypeError, KeyError):
            return reply('400 Bad Request',{'error':'Check the test registration, state and budget. Real vehicles require verified engine and drivetrain records.'})
        except Exception:
            return reply('503 Service Unavailable',{'error':'Service unavailable. Check My Garage before retrying.'})
    return app


class NoSelection(ValueError):
    pass


class ReportBusy(Exception):
    pass


def fulfill_report(payments, garage, generator, account, v, request, parts):
    """Only server-resolved principals, pilot identities and trusted catalogue rows."""
    active = payments.active(account,v)
    if not active:
        raise PermissionError()
    if not payments.throttle('report:'+account, 10):
        raise ReportBusy()
    report = generator(request,parts)
    if report['parts'] == []:
        raise NoSelection()
    if len(report['parts']) != 1 or report['parts'][0]['id'] != parts[0]['id']:
        raise ValueError()
    report['goal'] = request['mode']
    notes = {'street':'Confirm road and emissions compliance before fitting.',
             'track':'Check event rules and inspect the filter after dusty sessions.',
             'maximum_power':'Measure a baseline before further changes. Avoid unsupported tuning.',
             'best_value':'Compare installed quotes against the parts budget.',
             'safe_power':'Check maintenance history first.'}
    report['notice'] += ' ' + notes[request['mode']] + (
        ' Verify the factory airbox and seal. Stop if modified. ') + gain_note(parts[0])
    if active[1] == 'single':
        save_paid_report(payments.path,active[0],account,v,report)
    else:
        garage.save(account,v,report)
    print('STB pilot report saved', active[1], flush=True)
    return report
