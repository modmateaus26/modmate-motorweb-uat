"""Exercise all customer pages offline. Do not submit or pay."""
from pathlib import Path
import shutil
from urllib.parse import urlsplit,parse_qs
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]/'frontend'
pages=[p.relative_to(root) for p in root.rglob('*.html') if 'admin' not in p.parts]
base='https://www.shopthebuild.com.au/'
def serve(route):
    u=urlsplit(route.request.url)
    if u.path=='/api/report-unlock':
        return route.fulfill(json={'unlocked':parse_qs(u.query).get('reportId')==['saved']})
    if not route.request.url.startswith(base) or route.request.method!='GET':
        return route.abort()
    p=(root/u.path.lstrip('/')).resolve()
    if p.is_relative_to(root) and p.is_file():
        return route.fulfill(path=p)
    return route.abort()

with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=shutil.which('chromium') or shutil.which('google-chrome') or shutil.which('google-chrome-stable'))
    for width in [320,390,768,1440]:
        page=b.new_page(viewport={'width':width,'height':820})
        page.route('**/*',serve)
        page.set_default_timeout(8000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        for path in pages:
            page.goto(base+str(path))
            assert page.title() and not errors,(path,errors)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(width,path)
            assert page.locator('footer a[href="https://www.facebook.com/profile.php?id=61597309124080"]').count()==1
            assert page.locator('footer a[href="tel:+61411125773"]').count()==1
            assert page.locator('meta[property="og:image"]').count()==1
            body=page.locator('body').text_content() or ''
            assert 'Placeholder listing' not in body
            assert 'Example ·' not in body
            if str(path)=='index.html':
                checkout=page.locator('a[href="https://api.shopthebuild.com.au/builds"]')
                assert checkout.count()>=3
                assert checkout.filter(has_text='Unlock build report').count()>=2
                assert checkout.filter(has_text='Buy a build report').count()>=1
                assert page.locator('[data-report-hook]').count()>=3
                assert page.locator('meta[property="og:image"]').get_attribute('content')==base+'photos/vf-ss.jpg'
                photos=page.locator('.vf-photo img, .component-photos img')
                assert photos.count()==3
                for image in photos.all():
                    image.scroll_into_view_if_needed()
                    image.evaluate("img=>img.decode()")
                    assert image.get_attribute('alt') and image.bounding_box()['width']>90
                if width<=390:
                    page.locator('#menuToggle').click()
                    assert page.locator('#site-nav .nav-links a[href="catalog.html"]').is_visible()
                    events_nav=page.locator('#site-nav .nav-links a[href="events.html"]')
                    assert events_nav.is_visible()
                    assert events_nav.bounding_box()['height']>=44
                    page.locator('#menuToggle').click()
                assert page.locator('#site-nav a[href="events.html"]').count()>=1
                assert page.locator('.events-teaser a[href="events.html"]').count()>=1
                assert page.locator('.events-teaser a[href="events.html#submit-event"]').count()==1
                teaser=page.locator('.events-teaser').inner_text()
                assert 'Launching our Australian events calendar' in teaser
                assert 'Be first on the calendar' in teaser
                text=page.locator('body').text_content()
                assert 'AI builds are coming soon' not in text
                assert 'A$1.10' in text and 'A$5 once for unlimited' in text
                page.locator('[data-report-hook]').first.click()
                assert 'Look up the car first' in (page.locator('#paywallStatus').text_content() or '')
                page.evaluate("async()=>{shopRememberReport('saved');await applyPaywall()}")
                assert 'unlocked' in page.locator('[data-report-hook]').first.text_content()
                page.evaluate('shopForgetReport()')
            if str(path)=='events.html':
                events=page.locator('body').text_content() or ''
                assert 'Launching our Australian events calendar' in events
                assert 'Submit a Car Show or Meet' in events
                assert 'Be first on the calendar' in events
                assert 'Featured Event Sponsor' in events
                assert page.locator('#eventStateFilters button').count()==9
                assert page.locator('#eventTypeFilters button').count()==5
                assert page.locator('#eventLaunchCards .events-state-card').count()==8
                assert page.locator('#eventSubmitForm').count()==1
                assert page.locator('#eventMailtoLink').get_attribute('href').startswith('mailto:hello@shopthebuild.com.au')
                page.locator('#eventStateFilters button[data-filter-value="VIC"]').click()
                assert page.locator('#eventLaunchCards .events-state-card').count()==1
                assert page.locator('#eventLaunchCards .events-state-card').get_attribute('data-state-card')=='VIC'
                radio=page.locator('#eventSubmitForm input[type="radio"]').first
                box=radio.bounding_box()
                assert box and box['width']<=28 and box['height']<=28
                page.locator('#eventTypeFilters button[data-filter-value="Track Day"]').click()
                assert page.locator('#eventTypeFilters button[data-filter-value="Track Day"]').get_attribute('aria-pressed')=='true'
                page.locator('#eventStateFilters button[data-filter-value="All"]').click()
                page.locator('#eventTypeFilters button[data-filter-value="All"]').click()
                assert page.locator('#eventLaunchCards .events-state-card').count()==8
                if width<=390:
                    page.locator('#menuToggle').click()
                    events_nav=page.locator('#site-nav .nav-links a[href="events.html"]')
                    assert events_nav.is_visible()
                    assert events_nav.bounding_box()['height']>=44
                    page.locator('#menuToggle').click()
            if str(path)=='terms.html':
                terms=page.locator('body').text_content() or ''
                assert 'not open yet' not in terms
                assert page.locator('a[href="https://api.shopthebuild.com.au/builds"]').count()>=1
                assert 'A$1.10' in terms and 'A$5 once' in terms
        page.close()
        print(width,len(pages),'passed',flush=True)
    b.close()
