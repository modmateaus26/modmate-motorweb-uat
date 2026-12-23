"""Offline account page exercise with synthetic Stripe, fitments and identity."""
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
from urllib.parse import urlsplit
from unittest.mock import patch
from playwright.sync_api import sync_playwright

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from test_commercial import fixture, ORIGIN


def check(browser,width):
    with tempfile.TemporaryDirectory() as folder:
        store=fixture(folder+'/orders.db')
        store.throttle=lambda owner:True
        account='owner'
        token=store.sessions.issue(account)
        def handle(route):
            req=route.request
            u=urlsplit(req.url)
            if u.hostname=='checkout.stripe.com':
                session=store.ledger.provider.data[u.path[1:]]
                session.update(status='complete',payment_status='paid')
                return route.fulfill(content_type='text/html',
                    body=f'<script>location.replace("{ORIGIN}/builds?return=1")</script>')
            if not req.url.startswith(ORIGIN+'/'):
                return route.abort()
            response=[]
            body=req.post_data_buffer or b''
            result=store(dict(PATH_INFO=u.path,REQUEST_METHOD=req.method,
                HTTP_COOKIE='__Host-stb_session='+token,HTTP_ORIGIN=ORIGIN,
                CONTENT_TYPE='application/json',CONTENT_LENGTH=len(body),
                **{'wsgi.input':io.BytesIO(body)}),lambda code,h:response.extend([int(code[:3]),dict(h)]))
            route.fulfill(status=response[0],headers=response[1],body=b''.join(result))
        ctx=browser.new_context(viewport=dict(width=width,height=820),service_workers='block')
        ctx.route('**/*',handle)
        page=ctx.new_page()
        page.set_default_timeout(12000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(ORIGIN+'/builds')
        loc=page.locator
        loc('#account').wait_for()
        for offer,plate in [('single','FIX123'),('unlimited','FIX456')]:
            def fill():
                loc('[name=plate]').fill(plate)
                loc('[name=state]').select_option('VIC')
                loc('[name=budget]').fill('400')
            fill()
            loc('button[value='+offer+']').click()
            loc('#reports article').filter(has_text=plate).first.wait_for()
            fill()
            loc('button[value=generate]').click()
            loc('#status').filter(has_text='Report saved').wait_for()
            assert 'Order reference' in loc('#reports').inner_text()
            assert 'Parts total · A$150.00 of A$400.00' in loc('#reports').inner_text()
            assert 'PAD1' in loc('#reports').inner_text()
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
        assert len(store.ledger.provider.data)==2 and not errors,errors
        store.sessions.revoke(token)
        page.reload()
        loc('#status').filter(has_text='Sign in').wait_for()
        assert loc('#account').is_hidden()
        token=store.sessions.issue('second')
        page.reload()
        loc('#account').wait_for()
        assert not loc('#reports').inner_text()
        token=store.sessions.issue(account)
        page.reload()
        loc('#reports article').nth(1).wait_for()
        assert len(store.ledger.provider.data)==2
        ctx.close()
        print(browser.browser_type.name,width,'passed',flush=True)


if __name__=='__main__':
    with sync_playwright() as pw, patch.dict(os.environ,BUILD_SALES_OPEN='true'):
        for engine in (pw.chromium,pw.firefox,pw.webkit):
            browser=engine.launch(executable_path=shutil.which('chromium') if engine.name=='chromium' else None)
            for width in (320,390,768,1440):
                check(browser,width)
            browser.close()
