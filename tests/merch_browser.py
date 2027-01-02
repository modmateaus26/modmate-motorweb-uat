"""Exercise the new storefront with a mocked checkout. No real payments."""
import os
import shutil
from pathlib import Path
from urllib.parse import unquote, urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'frontend'
HOME = 'https://www.shopthebuild.com.au'
CHECKOUT = 'https://checkout.stripe.com/c/pay/cs_test_merch'
BASKETS = []


def serve(route):
    request = route.request
    url = urlsplit(request.url)
    if url.hostname == 'www.shopthebuild.com.au':
        candidate = (ROOT / unquote(url.path.lstrip('/'))).resolve()
        if candidate.is_relative_to(ROOT) and candidate.is_file():
            return route.fulfill(path=candidate)
    if url.hostname == 'api.shopthebuild.com.au' and url.path == '/api/create-merch-checkout-session':
        headers = {
            'access-control-allow-origin': HOME,
            'access-control-allow-methods': 'POST, OPTIONS',
            'access-control-allow-headers': 'content-type',
        }
        if request.method == 'OPTIONS':
            return route.fulfill(status=204, headers=headers)
        BASKETS.append(request.post_data_json)
        return route.fulfill(headers=headers, json={'url': CHECKOUT})
    if request.url == CHECKOUT:
        return route.fulfill(body='<h1>Mock Stripe Checkout</h1>', content_type='text/html')
    return route.abort()


def exercise(browser, width):
    page = browser.new_page(viewport={'width': width, 'height': 900})
    page.set_default_timeout(7000)
    page.route('**/*', serve)
    page.goto(HOME + '/merch.html')
    loc = page.locator
    expect(loc('.merch-card')).to_have_count(6)
    assert loc('#merchShop img').evaluate_all('images => images.every(image => image.complete && image.naturalWidth)')
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    expect(loc('#tee [data-size="2XL"]')).to_have_count(0)
    expect(loc('#tee [data-size="3XL"]')).to_have_count(0)
    expect(loc('#tee .merch-price')).to_have_text('A$55')
    loc('#tee [data-size="M"]').click()
    loc('#tee .merch-buy').click()
    expect(loc('#merchCartTotal')).to_have_text('Total A$64.95')
    expect(loc('#jumper .merch-price')).to_have_text('From A$82.50')
    loc('#jumper [data-size="5XL"]').click()
    expect(loc('#jumper .merch-price')).to_have_text('A$94.50')
    loc('#jumper .merch-buy').click()
    expect(loc('#merchCartTotal')).to_have_text('Total A$149.50')
    expect(loc('#merchCartShipping')).to_have_text('Shipping free')
    loc('#beanie .merch-buy').click()
    expect(loc('#merchCartList li')).to_have_count(3)
    page.get_by_role('button', name='Remove STB Cuffed Beanie — Black, one size').click()
    expect(loc('#merchCartList li')).to_have_count(2)
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    loc('#merchCheckout').click()
    page.wait_for_url(CHECKOUT)
    assert BASKETS[-1] == {
        'items': [
            {'sku': 'stb-tee', 'colour': 'black', 'size': 'M', 'option': '', 'quantity': 1},
            {'sku': 'stb-hoodie', 'colour': 'black', 'size': '5XL', 'option': '', 'quantity': 1},
        ],
        'successUrl': HOME + '/merch.html?merch=success',
        'cancelUrl': HOME + '/merch.html?merch=cancelled',
    }
    page.close()
    print(width, 'passed')


if __name__ == '__main__':
    with sync_playwright() as pw:
        with pw.chromium.launch(executable_path=os.getenv('STB_BROWSER') or shutil.which('chromium')) as browser:
            for width in (320, 390, 768, 1440):
                exercise(browser, width)
