"""Read-only production smoke test while the AI sales gate is closed."""
from urllib.parse import urlsplit, parse_qs, urljoin
import requests

base = 'https://api.shopthebuild.com.au'
issuer = 'https://shopthebuild.au.auth0.com'
with requests.Session() as browser:
    def get(url):
        return browser.get(url, timeout=15, allow_redirects=False)

    assert get(base+'/health').json()['build_database_ready_at_start'] is True
    page = get(base+'/builds')
    assert page.status_code == 200 and 'currently closed' in page.text
    assert 'value="single"' not in page.text and 'value="unlimited"' not in page.text
    assert get(base+'/api/builds').status_code == 401
    print('Database startup, closed purchases and signed-out account checks passed')
    login = get(base+'/login')
    assert login.status_code == 302
    url = login.headers['Location']
    assert url.split('?')[0] == issuer+'/authorize'
    params = parse_qs(urlsplit(url).query)
    assert params['redirect_uri'] == [base+'/callback']
    assert params['code_challenge_method'] == ['S256']
    assert params['response_type'] == ['code']
    assert len(params["client_id"][0]) == 32 and params["client_id"][0].isascii() and params["client_id"][0].isalnum(), "Check Auth0 production Client ID"
    assert all(params.get(key) for key in ('state','nonce','code_challenge'))
    print('Auth0 tenant, callback and PKCE checks passed')
    for _ in range(5):
        try:
            reply = get(url)
        except requests.RequestException:
            raise RuntimeError('Could not contact Auth0') from None
        if reply.status_code == 200:
            assert urlsplit(url).path.startswith('/u/login') and '<form' in reply.text
            print('Hosted sign-in form loaded. No credentials submitted.')
            break
        assert reply.status_code in (302,303)
        url = urljoin(url,reply.headers['Location'])
        assert url.startswith(issuer+'/')
    else:
        raise RuntimeError('Login did not reach hosted form')
