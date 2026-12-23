"""Exercise the actual hosted frontend and WSGI routes offline with test transports."""
import os
import sys
import tempfile
import shutil
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch
from playwright.sync_api import sync_playwright

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_pilot_once import Demo, ORIGIN


def exercise(browser,width,tmp):
    demo = Demo(tmp+'/pilot.db')
    errors = []

    def handle(route):
        req = route.request
        u = urlsplit(req.url)
        if u.hostname == 'checkout.stripe.com':
            sid = u.path[1:]
            demo.data['checkout/sessions/'+sid].update(status='complete',payment_status='paid')
            # WebKit cannot fulfil a redirect. Navigate from a synthetic checkout
            # document so the return request also goes through the local handler.
            assert sid.isascii() and sid.replace('_','').isalnum()
            return route.fulfill(content_type='text/html',
                body=f'<script>location.replace("{ORIGIN}/?session_id={sid}")</script>')
        if not req.url.startswith(ORIGIN+'/'):
            return route.abort()
        code,headers,body = demo.request(u.path,req.post_data_buffer or b'',method=req.method)
        route.fulfill(status=code,headers=headers,body=body)

    context = browser.new_context(offline=browser.browser_type.name == 'chromium',service_workers='block',viewport=dict(width=width,height=844))
    context.route('**/*',handle)
    page = context.new_page()
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.set_default_timeout(15000)
    page.goto(ORIGIN)
    loc = page.locator
    policy = loc('details').filter(has_text='Purchase terms, refunds and privacy')
    policy.locator('summary').click()
    for text in ('Australian Consumer Law','Stripe','OpenAI','Auth0','No subscription'):
        assert text in policy.inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    policy.locator('summary').click()
    loc('#spokes').select_option('10')
    assert loc('.rim').count()==20
    loc('#visualGarage header button').click()
    assert not loc('.rim').count()
    loc('#visualGarage header button').click()
    assert loc('.rim').count()==20
    loc('#locationFilter').fill('NSW brakes')
    assert 'Lidcombe' in loc('#matches').inner_text()
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    for offer,plate in [('single','PILOTGT'),('unlimited','PILOTGTS')]:
        if offer=='unlimited':
            loc('#plate').select_option(plate)
            loc('#vehicle').filter(has_text='86 GTS').wait_for()
        loc('#'+offer).click()
        page.wait_for_url('**/?session_id=*', wait_until='commit')
        loc('#generate').wait_for()
        assert loc('#plate').input_value()==plate
        loc('#generate').click()
        loc('#message').filter(has_text='Report saved').wait_for()
        assert '107.99' in loc('#reports').inner_text()
        assert 'dry-filter' in loc('#reports').inner_text()
        if offer=='single':
            assert loc('#offers').is_visible()
        else:
            page.reload()
            loc('#plate').select_option(plate)
            loc('#generate').click()
            loc('#reports article').nth(2).wait_for()
            assert loc('#offers').is_hidden()
    assert demo.created==[110,500]
    assert not errors,errors
    demo.sessions.revoke(demo.token)
    page.reload()
    loc('#login').wait_for()
    assert loc('#single').is_disabled()
    context.close()

    # New app objects, new session and a clean browser profile, same persistent ledger.
    demo = Demo(tmp+'/pilot.db')
    other = browser.new_context(offline=browser.browser_type.name == 'chromium',service_workers='block',viewport=dict(width=width,height=844))
    other.route('**/*',handle)
    page = other.new_page()
    page.set_default_timeout(15000)
    page.goto(ORIGIN)
    loc = page.locator
    loc('#reports article').nth(2).wait_for()
    loc('#plate').select_option('PILOTGTS')
    loc('#generate').click()
    loc('#reports article').nth(3).wait_for()
    assert loc('#history article').count()==2 and not demo.created
    other.close()
    print(width,'passed',flush=True)


if __name__=='__main__':
    with patch.dict(os.environ, AI_BUILD_ENABLED='true'), patch('pilot_payments.time') as clock, sync_playwright() as pw:
        import itertools
        clock.time.side_effect = itertools.count(1800000000, 11)
        name = os.environ.get('PILOT_BROWSER','chromium')
        engine = {'chromium':pw.chromium,'firefox':pw.firefox,'webkit':pw.webkit}[name]
        browser = engine.launch(executable_path=shutil.which('chromium') if name=='chromium' else None)
        for width in (320,390,1440):
            with tempfile.TemporaryDirectory() as tmp:
                exercise(browser,width,tmp)
        browser.close()
