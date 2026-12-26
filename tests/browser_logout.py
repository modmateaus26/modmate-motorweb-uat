"""Exercise the actual logout form and server with a local synthetic account."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import os, shutil, tempfile, threading
from unittest.mock import patch
from wsgiref.simple_server import make_server
from playwright.sync_api import sync_playwright
from test_commercial import fixture
from customer_auth import wrap_auth


def test_logout(engine):
    with tempfile.TemporaryDirectory() as folder, patch.dict(os.environ,
            AUTH0_DOMAIN='example.auth0.com', AUTH0_CLIENT_ID='fixture',
            AUTH0_CLIENT_SECRET='fixture', BUILD_SALES_OPEN='false'):
        path = folder + '/account.db'
        store = fixture(path)
        token = store.sessions.issue('fixture')
        origins = []
        def local(env, start):
            # No real credentials or network provider calls.
            env['HTTP_COOKIE'] = '__Host-stb_session=' + token
            if env['PATH_INFO'] == '/logout':
                origins.append(env.get('HTTP_ORIGIN'))
            return app(env, start)
        with make_server('127.0.0.1', 0, local) as server:
            base = 'http://127.0.0.1:' + str(server.server_port)
            app = wrap_auth(store, store.sessions, path, base)
            threading.Thread(target=server.serve_forever, daemon=True).start()
            browser = engine.launch(executable_path=shutil.which('chromium') if engine.name=='chromium' else None)
            try:
                page = browser.new_page()
                page.set_default_timeout(5000)
                page.goto(base+'/builds')
                page.locator('#logout button').click()
                assert origins == [base], origins
                page.locator('#status').filter(has_text='Sign in').wait_for()
                assert store.sessions.account(token) is None
                page.reload()
                page.locator('#status').filter(has_text='Sign in').wait_for()
                assert page.locator('#account').is_hidden()
                print(engine.name, 'logout and refresh passed')
            finally:
                browser.close()
                server.shutdown()


if __name__ == '__main__':
    with sync_playwright() as pw:
        for engine in (pw.chromium,pw.firefox,pw.webkit):
            test_logout(engine)
