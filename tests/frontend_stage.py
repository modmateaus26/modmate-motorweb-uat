"""Isolated frontend. Run with --interactive on a desktop or headless for CI."""
import json
import os
import shutil
import sqlite3
from contextlib import closing
import sys
import tempfile
import time
from functools import partial
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from browser_audit import ROOT, HOME
from test_staging_checkout_eligibility import ORIGIN, extract_function
from ai_build_policy import vehicle_key, SINGLE_BUILD_CENTS, MONTHLY_BUILD_CENTS
from ai_build_engine import generate_build
from build_checkout_service import start_checkout
from build_report_service import create_report
from build_orders import Orders
from build_subscriptions import Subscriptions
from garage_store import Garage
from report_catalogue_adapter import report_catalogue
from staging_payment_reconcile import reconcile

catalogue = partial(report_catalogue, staging_factory_airbox_fixture=True)
prices = {'single': SINGLE_BUILD_CENTS, 'monthly': MONTHLY_BUILD_CENTS}


def offers():
    config = json.loads((HERE / 'stage_offers.json').read_text())
    labels = {}
    for key, row in config.items():
        cents = row['aud_cents']
        if type(cents) is not int or cents != prices[key]:
            raise ValueError('Stage price must match the server policy')
        if row['enabled'] is True:
            suffix = 'one build' if key == 'single' else 'monthly unlimited builds per registration'
            labels[key] = f'A${cents/100:.2f} {suffix}'
    if not labels:
        raise ValueError('No stage offers')
    return labels


class Stage:
    def __init__(self, path):
        self.path = path
        self.orders, self.subs, self.garage = Orders(path), Subscriptions(path), Garage(path)
        self.offers = offers()
        # Avoid importing the Render entry point, which performs external startup checks.
        scope = {'os': os}
        for name in ('resolve_pilot_vehicle', 'staging_checkout_eligibility'):
            exec(extract_function(name), scope)
        self.resolve = scope['resolve_pilot_vehicle']
        self.eligible = scope['staging_checkout_eligibility']

    def pilot(self, plate):
        if plate not in ('PILOTGT', 'PILOTGTS'):
            raise ValueError('Pilot required')
        key = vehicle_key('VIC', plate)
        identity = self.resolve(key)
        part, = catalogue(identity)
        return key, identity, part

    def order(self, plate, part, offer):
        key, identity, item = self.pilot(plate)
        if part != item['id'] or offer not in self.offers:
            raise ValueError('Invalid selection')
        active = self.subs.find_active('demo', key, int(time.time()))
        oid = None
        if not active:
            params = {}

            def simulate(**data):
                params.update(data)
                return {'url': '/offline'}

            oid = start_checkout(account='demo', vehicle=key, offer=offer, orders=self.orders,
                                 stripe_create=simulate, site_origin=ORIGIN, sandbox=True,
                                 eligibility=self.eligible)['order_id']
            sid = 'cs_test_' + oid
            sub = 'sub_' + oid
            line, = params['line_items']
            items = {'data':[dict(quantity=line['quantity'], price={'id':line['price']})]}
            session = dict(id=sid, livemode=False, status='complete', payment_status='paid',
                           mode=params['mode'], currency='aud', amount_total=prices[offer],
                           client_reference_id=params['client_reference_id'], metadata=params['metadata'],
                           payment_intent='pi_'+oid, subscription=sub)
            responses = {'checkout/sessions/'+sid:session, 'checkout/sessions/'+sid+'/line_items':items}
            if offer == 'monthly':
                responses['subscriptions/'+sub] = dict(id=sub, livemode=False, status='active',
                    metadata=params['subscription_data']['metadata'], items=items,
                    current_period_end=int(time.time())+3600, latest_invoice='in_'+oid)
                responses['invoices/in_'+oid] = dict(id='in_'+oid, livemode=False, status='paid',
                                                      currency='aud', amount_paid=prices[offer])
            reconcile(path=self.path, account='demo', order_id=oid, session_id=sid,
                      orders=self.orders, subscriptions=self.subs, get=responses.__getitem__)
            if offer == 'monthly':
                oid = None

        def transport(_):
            return {'choices':[{'message':{'content':json.dumps({'selected_ids':[part]})}}]}

        result = create_report(path=self.path, account='demo', vehicle=key, mode='best_value',
                               budget_cents=item['price_cents'], order_id=oid, subscription_id=None,
                               subscriptions=self.subs, garage=self.garage, resolve_vehicle=self.resolve,
                               verified_catalogue=catalogue, generator=partial(generate_build, transport=transport))
        report = result['report']
        return (f"Saved · {plate} VIC · Toyota 86 {identity['variant']} · "
                f"{report['parts'][0]['part_number']} · Parts A${report['parts_total_cents']/100:.2f}. "
                + report['notice'])

    def route(self, route):
        req = route.request
        url = urlsplit(req.url)
        if not req.url.startswith(HOME):
            return route.abort()
        if url.path == '/pilot-order' and req.method == 'POST':
            try:
                return route.fulfill(json=self.order(**json.loads(req.post_data)))
            except (ValueError, PermissionError, TypeError):
                return route.fulfill(status=400, body='Invalid pilot selection')
        if req.method != 'GET':
            return route.abort()
        if url.path == '/pilot-garage':
            return route.fulfill(json=[row['plate']+' VIC · '+row['report']['parts'][0]['part_number']
                                       for row in self.garage.list('demo')])
        if url.path == '/api/motorweb/lookup':
            q = parse_qs(url.query)
            if q.get('jurisdiction') != ['VIC'] or q.get('plate') not in (['PILOTGT'], ['PILOTGTS']):
                return route.fulfill(status=404, body='{}')
            plate = q['plate'][0]
            _, car, item = self.pilot(plate)
            label = '2015 Toyota 86 '+car['variant']+' · '+plate+' VIC'
            car.update({'body-style':car['body'], 'vehicle-description':label,
                        'pilot':dict(plate=plate, name=item['name'], part=item['id'],
                                     label=label, offers=self.offers)})
            return route.fulfill(json={'vehicles':[car]})
        path = (ROOT / (url.path.lstrip('/') or 'index.html')).resolve()
        if not path.is_relative_to(ROOT) or not path.is_file():
            return route.abort()
        if path.name == 'paywall-config.js':
            return route.fulfill(content_type='text/javascript', body='window.PAYWALL_ENABLED=false;')
        if path.name == 'motorweb-config.js':
            return route.fulfill(content_type='text/javascript',
                body="window.modmateMotorWebEndpoint=location.origin+'/api/motorweb/lookup';")
        if path.name == 'motorweb-lookup.js':
            js = path.read_text()
            return route.fulfill(content_type='text/javascript', body=js+'\n'+(HERE/'stage_panel.js').read_text())
        return route.fulfill(path=path)


def journey(page, stage):
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.set_default_timeout(4500)
    page.goto(HOME+'#car')
    loc = page.locator
    loc('#regoNumber').fill('BAD')
    loc('#regoLookup').click()
    page.get_by_text('No match. Check your state or try the VIN.').wait_for()
    assert loc('#pilot form').is_hidden()
    for plate, offer in [('PILOTGT','single'), ('PILOTGTS','monthly')]:
        loc('#regoNumber').fill(plate)
        loc('#regoLookup').click()
        loc('#regoStatus button').click()
        loc('#pilot input').check()
        loc('#pilot select').select_option(offer)
        loc('#pilot button').click()
        loc('#pilot output').filter(has_text=plate+' VIC').wait_for()
        assert '33-2300' in loc('#pilot output').inner_text()
        assert 'A$107.99' in loc('#pilot output').inner_text()
        if offer == 'monthly':
            loc('#pilot button').click()
            loc('#pilot li').nth(2).wait_for()
    page.reload()
    loc('#pilot li').nth(2).wait_for()
    assert loc('#pilot li').count() == 3
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    assert not errors, errors
    assert not stage.garage.list('another')
    with closing(sqlite3.connect(stage.path)) as db:
        assert db.execute('SELECT plate, amount, consumed FROM build_orders ORDER BY plate').fetchall() == [
            ('PILOTGT', 110, 1), ('PILOTGTS', 500, 0)]
    assert stage.subs.find_active('demo', vehicle_key('VIC','PILOTGTS'), int(time.time()))
    assert not stage.subs.find_active('demo', vehicle_key('VIC','PILOTGT'), int(time.time()))
    print('Pilot journey passed', page.viewport_size)


if __name__ == '__main__':
    interactive = '--interactive' in sys.argv
    with tempfile.TemporaryDirectory() as tmp, patch.dict(os.environ, AI_BUILD_ENABLED='true',
            STRIPE_BUILD_SINGLE_PRICE_ID='price_single', STRIPE_BUILD_MONTHLY_PRICE_ID='price_monthly'), sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which('chromium'), headless=not interactive)
        for width in ([1280] if interactive else [390, 1440]):
            stage = Stage(str(Path(tmp)/f'{width}.db'))
            context = browser.new_context(offline=True, service_workers='block', viewport=dict(width=width,height=844))
            context.route('**/*', stage.route)
            page = context.new_page()
            if interactive:
                page.goto(HOME+'#car')
                page.wait_for_event('close', timeout=0)
            else:
                journey(page, stage)
            context.close()
        browser.close()
