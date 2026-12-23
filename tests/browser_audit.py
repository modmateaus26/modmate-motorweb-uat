"""Run with python tests/browser_audit.py and Playwright + Chromium.
Only intercepted requests are served. No remote site, payment or form delivery.
"""
import base64
import json
import shutil
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / "frontend"
HOME = "http://localhost/"
ERRORS = []
LOOKUPS = []


def serve(route):
    u = urlsplit(route.request.url)
    if u.path == "/api/build/session":
        return route.fulfill(json={"account": False})
    if u.path == "/api/motorweb/lookup":
        LOOKUPS.append(parse_qs(u.query))
        return route.fulfill(json={"vehicles": [dict(make="Audi", model="S3", year=2018,
                                                     variant="S3", **{"body-style": "Sedan"})]})
    if u.path == "/api/report-unlock":
        return route.fulfill(json={"unlocked": parse_qs(u.query)["reportId"] == ["paid-test"]})
    if u.hostname != "localhost":
        if route.request.method != "GET":
            ERRORS.append("Unexpected external submission")
        return route.abort()
    path = (ROOT / (u.path.lstrip("/") or "index.html")).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file():
        ERRORS.append(u.path)
        return route.fulfill(status=404)
    route.fulfill(path=path)


def fits(page):
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), page.url


def exercise(page, width):
    page.set_default_timeout(4000)
    page.on("pageerror", lambda exc: ERRORS.append(str(exc)))
    page.route("**/*", serve)
    loc = page.locator
    for html in sorted(ROOT.rglob("*.html")):
        page.goto(HOME + str(html.relative_to(ROOT)))
        page.wait_for_load_state("networkidle")
        fits(page)
    page.goto(HOME + "#car")
    page.wait_for_function("location.hash === '#car'")
    if loc("#menuToggle").is_visible():
        loc("#menuToggle").click()
        assert loc("#menuToggle").get_attribute("aria-expanded") == "true"
        page.keyboard.press("Escape")
        assert loc("#menuToggle").get_attribute("aria-expanded") == "false"
    for value, expected in [("cb-03", {"plate": ["CB03"], "jurisdiction": ["QLD"]}),
                            ("6G1FF4EP0FL101726", {"vin": ["6G1FF4EP0FL101726"]})]:
        loc("#regoState").select_option("QLD")
        loc("#regoNumber").fill(value)
        loc("#regoNumber").press("Enter")
        loc("#regoStatus button").wait_for()
        assert LOOKUPS[-1] == expected
    loc("#regoStatus button").click()
    assert loc("#modsGrid .add-mod").count() == 0
    assert "Confirm exact engine" in loc("#baseline").text_content()
    loc('[data-finder-tab="rego"]').click()
    before = len(LOOKUPS)
    for bad in ("I"*17, "A"*16, "A"*18):
        loc("#regoNumber").fill(bad)
        loc("#regoLookup").click()
        assert "17-character" in loc("#regoStatus").inner_text()
    assert len(LOOKUPS) == before
    for change in ({"year":2000}, {"engine":"diesel"}, {"model":"S"}, {"variant":"RS3"}):
        assert not page.evaluate("""change => resolveShopVehicle({
            make:'Audi', model:'S3', year:2018, ...change}).matched""", change)
        assert loc("#modsGrid .add-mod").count() == 0
    loc("#showManual").click()
    for field, value in dict(make="Audi", model="S3", year="2018").items():
        loc(f'[data-entry="{field}"]').fill(value)
    loc('[data-entry="body"]').select_option("Sportback")
    loc(".use-vehicle").click()
    loc("#livePreview [data-report-hook]").click()
    assert loc("#paywallStatus").is_visible()
    assert "Look up" in loc("#paywallStatus").text_content()
    page.evaluate("async()=>{shopRememberReport('pending-test'); await applyPaywall()}")
    assert loc("#builder").is_hidden()
    loc("#livePreview [data-report-hook]").click()
    loc("#paywallStatus").filter(has_text="Access could not be confirmed").wait_for()
    assert "A$1.10" in loc("#reportExplainer").inner_text()
    assert "A$5 once for unlimited" in loc("#reportExplainer").inner_text()
    page.evaluate("async()=>{shopRememberReport('paid-test'); await applyPaywall()}")
    assert loc("#builder").is_visible()
    assert "unlocked" in loc("#livePreview [data-report-hook]").text_content()
    page.evaluate("shopForgetReport()")
    assert "213 kW / 286 hp" in loc("#baseline").text_content()
    assert page.evaluate("moneyNums('$1200–$2,500')") == [1200,2500]
    assert page.evaluate("moneyNums('$107.99')") == [107.99,107.99]
    for name in ("ECU calibration", "High-flow intake", "Suspension setup",
                 "Performance tyres", "Street brake package", "Compliant cat-back exhaust"):
        loc(f'.add-mod[data-mod="{name}"]').click()
    assert "+29–71 hp" in loc("#gainTotal").text_content()
    assert loc("#buildCount").text_content() == "6"
    assert "Generic hatch" in loc("#visualGarage .vg-vehicle").text_content()
    assert "2 selected without" in loc("#visualGarage output").text_content()
    assert "Suspension" in loc("#visualGarage output").text_content()
    loc("#visualGarage button").click()
    assert "Stock" in loc("#visualGarage output").text_content()
    loc("#visualGarage button").click()
    fits(page)
    loc("#state").select_option("NSW")
    assert "Transport for NSW" in loc("#legalAlert").text_content()
    loc("#budget").select_option("2000")
    assert not loc('.add-mod[data-mod="Vehicle wrap"]').count()
    loc("#budget").select_option("999999")
    wrap = loc('.add-mod[data-mod="Vehicle wrap"]')
    wrap.click()
    assert "quotes" in loc("#fittedTotal").text_content()
    assert "wrap" in loc("#visualGarage output").text_content()
    wrap.click()
    assert loc("#fittedTotal").text_content().endswith("10,175")
    loc("#reviewName").fill("Test")
    loc("#reviewText").fill("Local trial")
    loc("#reviewForm button").click()
    assert "Local trial" in loc("#reviewList").text_content()
    loc("#saveBuild").click()
    assert loc("#garageList [data-load]").count() == 1
    page.reload()
    assert loc("#results").is_hidden()
    page.evaluate("resolveShopVehicle({make:'Audi',model:'S3',year:2019})")
    loc("#garageList [data-load]").click()
    assert loc("#vehicleName").text_content() == "2018 Audi S3"
    assert loc("#buildCount").text_content() == "6"
    loc("#garageList").evaluate("e=>e.scrollIntoView({block:'center',behavior:'instant'})")
    loc("#garageList [data-remove]").click()
    assert loc("#garageList [data-load]").count() == 0
    shared = base64.b64encode(json.dumps(page.evaluate("buildSnapshot()")).encode()).decode()
    page.goto(HOME+"?build="+shared)
    assert loc("#vehicleName").text_content() == "2018 Audi S3"
    assert loc("#buildCount").text_content() == "6"
    assert "Local trial" in loc("#reviewList").text_content()
    loc("#holleyCustomiserRoot [name=finish]").select_option("black")
    assert "460" in loc("[data-summary-price]").inner_text()
    loc("#holleyAdd").click()
    loc("#holleyCustomiserRoot [data-remove]").click()
    assert loc("#holleyCustomiserRoot [data-remove]").count() == 0
    loc("#directorySuburb").fill("Lidcombe, NSW 2141")
    loc("#directorySuburb").press("Enter")
    loc("#directoryResults li").wait_for()
    assert "Lidcombe" in loc("#directoryResults a").get_attribute("href")
    loc("#directorySpecialty").select_option(label="Dyno tuning")
    assert loc("#directoryEmpty").is_visible()
    loc("#directorySpecialty").select_option(label="Suspension and brakes")
    for place in ("2141", "nsw", "Lidcombe"):
        loc("#directorySuburb").fill(place)
        assert loc("#directoryResults li").count() == 1
    for place in ("Melbourne", "999", "brakes"):
        loc("#directorySuburb").fill(place)
        assert loc("#directoryEmpty").is_visible()
    loc("#contactSubmit").click()
    assert loc("#contactEmail").get_attribute("aria-invalid") == "true"
    for form in ("#newsletterForm", "#workshopApplication"):
        assert not loc(form).evaluate("f=>f.checkValidity()")
    page.goto(HOME+"?section=bike#motorbike-planner")
    loc("#bikePlanner input").first.click()
    loc("#bikePlanner [data-action=save]").click()
    page.reload()
    assert loc("#bikePlanner input").first.is_checked()
    loc("#bikePlanner [data-action=clear]").click()
    assert not loc("#bikePlanner input").first.is_checked()
    loc('#motorbikeDirectory [data-state="VIC"]').click()
    assert loc("#motorbikeDirectory [data-role=list] h3").count() > 0
    loc("#motorbikeDirectory input").fill("no-such-workshop")
    assert loc("#motorbikeDirectory [data-role=list] h3").count() == 0
    fits(page)
    page.goto(HOME+"catalog.html")
    loc('[data-model="VF"]').click()
    assert loc('[data-role="board"] article').count() > 0
    loc('[data-role="search"]').fill("no-such-part")
    assert not loc('[data-role="board"] article').count()
    fits(page)
    assert not ERRORS, ERRORS
    print(width, "passed", flush=True)


if __name__ == "__main__":
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=shutil.which("chromium"))
        for width in (320, 390, 768, 1440):
            exercise(browser.new_page(viewport={"width":width,"height":844},
                                      has_touch=width < 600), width)
        browser.close()
