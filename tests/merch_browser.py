"""Check the merch shop locally or against the deployed site without paying."""
import json
import os
import shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit

root = Path(__file__).resolve().parents[1] / 'frontend'
base = 'https://www.shopthebuild.com.au/'
live = os.getenv('MERCH_LIVE_TEST') == '1'
checkout_bodies = []


def route(r):
    url = r.request.url
    if url.startswith('https://api.shopthebuild.com.au/api/create-merch-checkout-session'):
        if r.request.method == 'POST':
            checkout_bodies.append(json.loads(r.request.post_data or '{}'))
            return r.fulfill(
                status=200,
                content_type='application/json',
                body=json.dumps({'url': base + 'merch.html?merch=success'})
            )
        return r.fulfill(status=204, body='')
    if not url.startswith(base) or r.request.method != 'GET':
        return r.abort()
    if live:
        return r.continue_()
    p = (root / urlsplit(url).path.lstrip('/')).resolve()
    if p.is_relative_to(root) and p.is_file():
        return r.fulfill(path=p)
    return r.abort()


with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome') or shutil.which('google-chrome-stable'))
    for width in (320, 390, 768, 1440):
        checkout_bodies.clear()
        p = browser.new_page(viewport=dict(width=width, height=860))
        p.set_default_timeout(8000)
        errors = []
        p.on('pageerror', lambda e: errors.append(str(e)))
        p.route('**/*', route)
        p.goto(base + 'index.html')
        link = p.locator('#site-nav a[href="merch.html"]')
        if not link.is_visible():
            p.locator('#menuToggle').click()
        assert link.is_visible()
        assert p.locator('.merch-teaser-grid a').count() == 5
        teaser = p.locator('.merch-teaser').inner_text()
        assert 'A$64' in teaser and 'A$40' in teaser and 'A$30' in teaser
        assert 'A$7' in teaser and 'A$24' in teaser
        assert 'A$9.95 flat AU shipping (free over A$100)' in teaser
        assert 'Printful' in teaser
        assert p.locator('.merch-teaser a[href="merch.html#pants"]').count() == 0
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
        link.click()
        p.locator('#hoodie').wait_for()
        assert p.locator('.merch-card').count() == 5
        assert p.locator('#pants').count() == 0
        assert p.locator('#hoodie-designs').count() == 0
        assert p.locator('#tee-designs').count() == 0
        page_text = p.locator('body').inner_text()
        assert 'A$9.95 flat AU shipping (free over A$100)' in page_text
        assert 'Printed on demand and shipped straight to you via Printful.' in page_text
        assert p.locator('#hoodie .merch-price').inner_text() == 'A$64'
        assert p.locator('#tee .merch-price').inner_text() == 'A$40'
        assert p.locator('#cap .merch-price').inner_text() == 'A$30'
        assert p.locator('#sticker .merch-price').inner_text() == 'A$7'
        assert p.locator('#mug .merch-price').inner_text() == 'A$24'
        assert p.locator('#hoodie .merch-swatches button').count() == 1
        assert p.locator('#tee .merch-swatches button').count() == 1
        assert p.locator('#cap .merch-swatches button').count() == 1
        assert p.locator('#sticker .merch-swatches button').count() == 1
        assert p.locator('#mug .merch-swatches button').count() == 1
        assert p.locator('#hoodie .merch-sizes button').all_text_contents() == ['S', 'M', 'L', 'XL', '2XL']
        assert p.locator('#tee .merch-sizes button').all_text_contents() == ['S', 'M', 'L', 'XL', '2XL']
        assert p.locator('#cap .merch-sizes button').all_text_contents() == ['One size']
        assert p.locator('#sticker .merch-options button').all_text_contents() == ['3"×3"', '4"×4"']
        assert p.locator('#mug .merch-options button').all_text_contents() == ['11oz', '15oz']
        assert p.locator('.preview-size').count() == 0
        assert p.locator('.preview-colour').count() == 0
        assert p.locator('#hoodie img').first.get_attribute('src') == 'merch/jumper-black.webp'
        assert p.locator('#tee img').first.get_attribute('src') == 'merch/tee-black-front.webp'
        assert p.locator('#cap img').first.get_attribute('src') == 'merch/cap-black.webp'
        assert p.locator('#sticker .merch-badge').count() == 1
        assert p.locator('#mug .merch-badge').count() == 1
        p.locator('#hoodie img').first.evaluate('img=>img.decode()')
        p.locator('#tee img').first.evaluate('img=>img.decode()')
        p.locator('#cap img').first.evaluate('img=>img.decode()')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
        for ident in ('hoodie', 'tee', 'cap', 'sticker', 'mug'):
            p.locator('.merch-links a[href="#' + ident + '"]').click()
            assert p.url.endswith('#' + ident)
        p.locator('#hoodie .merch-sizes button[data-size="M"]').click()
        p.locator('#hoodie .merch-buy').click()
        p.locator('#merchCart').wait_for()
        cart = p.locator('#merchCart').inner_text()
        assert 'Build Spec Hoodie' in cart
        assert 'Items A$64' in cart
        assert 'Shipping A$9.95' in cart
        assert 'Total A$73.95' in cart
        assert cart.count('A$9.95 flat AU shipping (free over A$100)') == 1
        p.locator('#tee .merch-sizes button[data-size="L"]').click()
        p.locator('#tee .merch-buy').click()
        cart = p.locator('#merchCart').inner_text()
        assert 'Items A$104' in cart
        assert 'Shipping free' in cart
        assert 'Total A$104' in cart
        p.locator('#cap .merch-buy').click()
        p.locator('#sticker .merch-options button[data-option="3x3"]').click()
        p.locator('#sticker .merch-buy').click()
        p.locator('#mug .merch-options button[data-option="15oz"]').click()
        p.locator('#mug .merch-buy').click()
        p.locator('#merchCheckout').click()
        p.wait_for_url('**/merch.html?merch=success')
        assert checkout_bodies, 'checkout payload missing'
        payload = checkout_bodies[-1]
        assert set(payload) == {'items', 'successUrl', 'cancelUrl'}
        items = {(item['sku'], item['colour'], item['size'], item['option'], item['quantity']) for item in payload['items']}
        assert ('hoodie', 'black', 'M', '', 1) in items
        assert ('tee', 'black', 'L', '', 1) in items
        assert ('cap', 'black', 'one-size', '', 1) in items
        assert ('sticker', 'white', '3x3', '3x3', 1) in items
        assert ('mug', 'black', '15oz', '15oz', 1) in items
        assert payload['successUrl'].endswith('merch.html?merch=success')
        assert payload['cancelUrl'].endswith('merch.html?merch=cancelled')
        assert 'If Stripe took the payment' in p.locator('#merchBanner').inner_text()
        assert not errors, errors
        p.evaluate('scrollTo({top:0,behavior:"instant"})')
        p.screenshot(path='/tmp/merch-' + str(width) + '.png')
        p.close()
        print(width, 'passed', flush=True)
    browser.close()
