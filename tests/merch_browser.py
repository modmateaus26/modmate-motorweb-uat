"""Check the merch preview locally or against the deployed site without ordering."""
import os,shutil
from pathlib import Path
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit
root=Path(__file__).resolve().parents[1]/'frontend'
base='https://www.shopthebuild.com.au/'
live=os.getenv('MERCH_LIVE_TEST')=='1'
def route(r):
    if not r.request.url.startswith(base) or r.request.method!='GET':
        return r.abort()
    if live:
        return r.continue_()
    p=(root/urlsplit(r.request.url).path.lstrip('/')).resolve()
    if p.is_relative_to(root) and p.is_file():
        return r.fulfill(path=p)
    return r.abort()

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome') or shutil.which('google-chrome-stable'))
    for width in (320,390,768,1440):
        p=browser.new_page(viewport=dict(width=width,height=860))
        p.set_default_timeout(8000)
        errors=[]
        p.on('pageerror',lambda e:errors.append(str(e)))
        p.route('**/*',route)
        p.goto(base+'index.html')
        link=p.locator('#site-nav a[href="merch.html"]')
        if not link.is_visible(): p.locator('#menuToggle').click()
        assert link.is_visible()
        assert p.locator('.merch-teaser-grid a').count()==4
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        link.click()
        p.locator('#pants').wait_for()
        assert p.locator('.merch-card').count()==4
        assert 'wide-leg jeans' in p.locator('#pants').inner_text()
        assert "SHOPTHEBUILD" in p.locator("#pants").inner_text()
        assert p.locator('#pants img').get_attribute('src')=='merch/pants-graphite.webp?v=3'
        p.locator('#hoodie-designs img').evaluate('img=>img.decode()')
        assert p.locator('#hoodie-designs article').count()==3
        p.locator('#tee-designs img').evaluate('img=>img.decode()')
        assert p.locator('#tee-designs article').count()==3
        for style in ('Cuffed trackies','Straight-leg trackies','Cargos','Leggings','Jeans'):
            button=p.locator('#pants').get_by_role('button',name=style)
            button.click()
            assert button.get_attribute('aria-pressed')=='true'
            assert style.lower() in p.locator('#pants h3').inner_text().lower()
            p.locator('#pants img').evaluate('img=>img.decode()')
        assert p.locator('.preview-size').count()==10
        for size in p.locator('.preview-size').all():
            assert size.locator('optgroup').count()==2
            size.select_option(index=1)
            size.select_option(index=size.locator('option').count()-1)
        for colour in p.locator('.preview-colour').all():
            assert colour.locator('option').count()==10
            colour.select_option('navy')
        assert p.locator('#cap .preview-size option').count()==3
        assert p.locator('.merch-price').count()==10
        assert all('A$' in text for text in p.locator('.merch-price').all_text_contents())
        assert p.locator('.merch-buy:enabled').count()==0
        assert p.locator('#merchCart').is_hidden()
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),width
        for ident in ('cap','jumper','pants','tee'):
            p.locator('.merch-links a[href="#'+ident+'"]').click()
            assert p.url.endswith('#'+ident)
            card=p.locator('#'+ident)
            if not live:
                for btn in card.locator('.merch-swatches button').all():
                    btn.click()
                    assert btn.get_attribute('aria-pressed')=='true'
                    for img in card.locator('img').all():
                        img.evaluate('img=>img.decode()')
            card.locator('img').first.evaluate('img=>img.decode()')
        assert not errors,errors
        p.evaluate('scrollTo({top:0,behavior:"instant"})')
        p.screenshot(path='/tmp/merch-'+str(width)+'.png')
        p.close()
        print(width,'passed',flush=True)
    browser.close()
