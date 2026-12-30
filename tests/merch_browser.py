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
HOODIE_COLOURS = [
    'Black', 'Navy', 'Forest Green', 'Maroon',
    'White', 'Light Blue', 'Sport Grey', 'Sand',
]
TEE_COLOURS = HOODIE_COLOURS + ['Lime']
CAP_COLOURS = [
    'Black', 'Navy', 'Spruce', 'White',
    'Light Blue', 'Stone', 'Dark Grey', 'Cranberry',
]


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


def opacity(locator):
    locator.page.wait_for_timeout(250)
    return float(locator.evaluate('el => getComputedStyle(el).opacity'))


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
        assert p.locator('.merch-teaser-grid a').count() == 4
        teaser = p.locator('.merch-teaser').inner_text()
        assert 'A$30' in teaser and 'A$64' in teaser and 'A$40' in teaser
        assert 'A$9.95 flat AU shipping (free over A$100)' in teaser
        assert p.locator('.merch-teaser a[href="merch.html#pants"]').count() == 1
        assert p.locator('.merch-teaser a[href="merch.html#jumper"]').count() == 1
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
        link.click()
        p.locator('#jumper').wait_for()
        assert p.locator('.merch-card').count() == 4
        assert p.locator('.drop-card').count() == 7
        drop_text = p.locator('#drop01').inner_text()
        assert "Limited drop: once it's gone, it's gone" in drop_text
        assert 'From Spec to Street' in drop_text
        assert p.locator('#drop01Countdown').count() == 1
        assert p.locator('#drop01Days').inner_text() != '--'
        assert p.locator('#drop01').get_attribute('data-open') == 'true'
        assert p.locator('#drop01-tee-1 .merch-price').inner_text() == 'A$55'
        assert p.locator('#drop01-jumper-2 .merch-price').inner_text() == 'A$89'
        assert p.locator('#drop01-tee-1 .merch-sizes button').all_text_contents() == ['S', 'M', 'L', 'XL', '2XL']
        p.locator('#drop01-tee-1 img[data-view="front"]').evaluate('img=>img.decode()')
        p.locator('#drop01-tee-1 .drop-views button', has_text='Back').click()
        assert p.locator('#drop01-tee-1 img[data-view="back"]').evaluate('img=>img.classList.contains("is-active")')
        p.locator('#drop01-tee-1 .drop-views button', has_text='Sleeve').click()
        p.locator('#drop01-tee-1 img[data-view="sleeve"]').evaluate('img=>img.decode()')
        p.locator('#drop01-jumper-1 img[data-view="front"]').evaluate('img=>img.decode()')
        p.locator('#drop01-jumper-5 img[data-view="back"]').evaluate('img=>img.decode()')
        assert p.locator('#pants').count() == 1
        assert p.locator('#hoodie-designs').count() == 1
        assert p.locator('#tee-designs').count() == 1
        page_text = p.locator('body').inner_text()
        assert 'A$9.95 flat AU shipping (free over A$100)' in page_text
        assert p.locator('#jumper .merch-price').inner_text() == 'A$64'
        assert p.locator('#tee .merch-price').inner_text() == 'A$40'
        assert p.locator('#cap .merch-price').inner_text() == 'A$30'
        assert p.locator('#jumper .merch-swatches button').count() == 8
        assert p.locator('#tee .merch-swatches button').count() == 9
        assert p.locator('#cap .merch-swatches button').count() == 8
        assert p.locator('#jumper .merch-swatches button').evaluate_all(
            'els => els.map(el => el.getAttribute("aria-label"))'
        ) == HOODIE_COLOURS
        assert p.locator('#tee .merch-swatches button').evaluate_all(
            'els => els.map(el => el.getAttribute("aria-label"))'
        ) == TEE_COLOURS
        assert p.locator('#cap .merch-swatches button').evaluate_all(
            'els => els.map(el => el.getAttribute("aria-label"))'
        ) == CAP_COLOURS
        assert p.locator('#jumper .merch-swatches button[aria-label="Lime"]').count() == 0
        assert p.locator('#cap .merch-swatches button[aria-label="Lime"]').count() == 0
        assert 'Volt Lime' not in page_text
        assert 'Baby Blue' not in page_text
        assert 'Grey Marle' not in page_text
        assert 'Coming soon' not in p.locator('#jumper').inner_text()
        p.locator('#tee .merch-swatches button[aria-label="Lime"]').click()
        assert p.locator('#tee img.is-front').get_attribute('src') == 'merch/tee-volt-lime-front.webp'
        assert p.locator('#tee img.is-back').get_attribute('src') == 'merch/tee-volt-lime-back.webp'
        p.locator('#tee .merch-swatches button[aria-label="Black"]').click()
        assert p.locator('#jumper .merch-sizes button').all_text_contents() == ['S', 'M', 'L', 'XL', 'XXL']
        assert p.locator('#tee .merch-sizes button').all_text_contents() == ['S', 'M', 'L', 'XL', 'XXL']
        assert p.locator('#cap .merch-sizes button').count() == 0
        assert p.locator('#jumper img').first.get_attribute('src') == 'merch/jumper-black.webp'
        assert p.locator('#tee img.is-front').get_attribute('src') == 'merch/tee-black-front.webp'
        assert p.locator('#tee img.is-back').get_attribute('src') == 'merch/tee-black-back.webp'
        assert p.locator('#cap img').first.get_attribute('src') == 'merch/cap-black.webp'
        p.locator('#jumper .merch-swatches button[aria-label="Sand"]').click()
        assert p.locator('#jumper img').first.get_attribute('src') == 'merch/jumper-sand.webp'
        p.locator('#jumper .merch-swatches button[aria-label="Light Blue"]').click()
        assert p.locator('#jumper img').first.get_attribute('src') == 'merch/jumper-baby-blue.webp'
        p.locator('#jumper .merch-swatches button[aria-label="Navy"]').click()
        assert p.locator('#jumper img').first.get_attribute('src') == 'merch/jumper-navy.webp'
        p.locator('#tee .merch-swatches button[aria-label="Black"]').click()
        assert p.locator('#tee img.is-front').get_attribute('src') == 'merch/tee-black-front.webp'
        assert p.locator('#tee img.is-back').get_attribute('src') == 'merch/tee-black-back.webp'
        assert p.locator('#tee .merch-views button').nth(0).get_attribute('aria-pressed') == 'true'
        assert p.locator('#tee .merch-views button').nth(1).get_attribute('aria-pressed') == 'false'
        p.locator('#tee .merch-photo').hover()
        assert opacity(p.locator('#tee img.is-front')) == 1
        assert opacity(p.locator('#tee img.is-back')) == 0
        p.locator('#tee .merch-views button', has_text='Back').click()
        assert p.locator('#tee .merch-views button').nth(0).get_attribute('aria-pressed') == 'false'
        assert p.locator('#tee .merch-views button').nth(1).get_attribute('aria-pressed') == 'true'
        assert opacity(p.locator('#tee img.is-front')) == 0
        assert opacity(p.locator('#tee img.is-back')) == 1
        p.locator('#tee .merch-views button', has_text='Front').click()
        assert opacity(p.locator('#tee img.is-front')) == 1
        assert opacity(p.locator('#tee img.is-back')) == 0
        p.locator('#jumper img').first.evaluate('img=>img.decode()')
        p.locator('#tee img.is-front').evaluate('img=>img.decode()')
        p.locator('#tee img.is-back').evaluate('img=>img.decode()')
        p.locator('#cap img').first.evaluate('img=>img.decode()')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'), width
        for ident in ('drop01', 'cap', 'jumper', 'hoodie-designs', 'pants', 'tee', 'tee-designs'):
            p.locator('.merch-links a[href="#' + ident + '"]').click()
            assert p.url.endswith('#' + ident)
        p.locator('#jumper .merch-sizes button[data-size="M"]').click()
        p.locator('#jumper .merch-buy').click()
        p.locator('#merchCart').wait_for()
        cart = p.locator('#merchCart').inner_text()
        assert 'Sleeve-print hoodie' in cart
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
        p.locator('#cap .merch-swatches button[aria-label="Spruce"]').click()
        assert p.locator('#cap img').first.get_attribute('src') == 'merch/cap-forest-green.webp'
        p.locator('#cap .merch-buy').click()
        p.locator('#merchCheckout').click()
        p.wait_for_url('**/merch.html?merch=success')
        assert checkout_bodies, 'checkout payload missing'
        payload = checkout_bodies[-1]
        assert set(payload) == {'items', 'successUrl', 'cancelUrl'}
        items = {(item['sku'], item['colour'], item['size'], item['option'], item['quantity']) for item in payload['items']}
        assert ('jumper', 'navy', 'M', '', 1) in items
        assert ('tee', 'black', 'L', '', 1) in items
        assert ('cap', 'spruce', 'adjustable', '', 1) in items
        assert payload['successUrl'].endswith('merch.html?merch=success')
        assert payload['cancelUrl'].endswith('merch.html?merch=cancelled')
        assert 'If Stripe took the payment' in p.locator('#merchBanner').inner_text()
        p.goto(base + 'merch.html')
        p.locator('#drop01-jumper-2').wait_for()
        p.locator('#drop01-jumper-2 .merch-sizes button[data-size="L"]').click()
        p.locator('#drop01-jumper-2 .merch-buy').click()
        p.locator('#merchCart').wait_for()
        drop_cart = p.locator('#merchCart').inner_text()
        assert 'Build Spec Lockup Sleeve Hoodie' in drop_cart
        assert 'Items A$89' in drop_cart
        p.locator('#merchCheckout').click()
        p.wait_for_url('**/merch.html?merch=success')
        drop_payload = checkout_bodies[-1]
        drop_items = {(item['sku'], item['colour'], item['size'], item['quantity']) for item in drop_payload['items']}
        assert ('drop01-jumper-2', 'black', 'L', 1) in drop_items
        assert not errors, errors
        p.evaluate('scrollTo({top:0,behavior:"instant"})')
        p.screenshot(path='/tmp/merch-' + str(width) + '.png')
        p.close()
        print(width, 'passed', flush=True)
    browser.close()
