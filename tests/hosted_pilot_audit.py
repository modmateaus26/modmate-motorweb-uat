"""Opt-in read-only audit of the deployed sandbox. No external navigation or payments."""
import shutil
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright

ORIGIN = 'https://shopthebuild-build-staging.onrender.com'


def check(browser, width):
    errors = []
    page = browser.new_page(viewport=dict(width=width,height=850),has_touch=width<600)
    page.set_default_timeout(12000)
    page.on('pageerror', lambda error: errors.append(str(error)))
    page.on('response',lambda response: errors.append(response.status) if response.status>=400 else None)
    page.route('**/*',lambda r: r.continue_() if r.request.url.startswith(ORIGIN+'/')
               and r.request.method=='GET' else r.abort())
    response = page.goto(ORIGIN)
    assert response.ok and 'no-store' in response.headers['cache-control']
    assert "frame-ancestors 'none'" in response.headers['content-security-policy']
    loc = page.locator
    loc('#login').wait_for()
    for link in loc('a[href]').all():
        target = link.get_attribute('href')
        if target.startswith('#'):
            assert loc(target).count()==1
            link.click()
            assert urlsplit(page.url).fragment==target[1:]
        else:
            assert target=='/login'
    for offer, price in [('single','A$1.10'),('unlimited','A$5.00')]:
        assert loc('#'+offer).is_disabled() and price in loc('#'+offer).inner_text()
    loc('#plate').select_option('PILOTGTS')
    loc('#spokes').select_option('6')
    assert loc('.rim').count()==12
    loc('#visualGarage header button').click()
    assert loc('.rim').count()==0
    loc('#visualGarage header button').click()
    loc('#locationFilter').fill('Lidcombe')
    loc('#matches article').wait_for()
    loc('#locationFilter').fill('no-match-000')
    loc('#matches').filter(has_text='No matching workshops').wait_for()
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    assert not errors, errors
    page.close()
    print(width,'hosted checks passed',flush=True)


if __name__=='__main__':
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=shutil.which('chromium'))
        for width in (320,390,768,1440):
            check(browser,width)
        browser.close()
