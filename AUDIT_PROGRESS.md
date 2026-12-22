# ShopTheBuild Australia | Staging audit

## Release record

Work stayed on `modmateaus26/modmate-motorweb-uat` branch `staging-checkout-eligibility-fix`. Base 4992806. Commit 858f4cf covers lookup and catalogue safeguards. Commit e270f72 covers the browser experience and regression coverage.

Render deployment `dep-dclbkqgu01pc738ot38g` of e270f72 went live on [build staging](https://shopthebuild-build-staging.onrender.com/health). Health returned HTTP 200 with environment test. Anonymous requests to /account-test, /report-test and /api/build/garage each returned 401. Startup checks passed for both Stripe prices, existing sandbox payment and subscription checkouts, active subscription and four catalogue checks.

This service runs the authenticated build test application. The static website was exercised locally. The separate MotorWeb UAT service was queried using test cases only and was not redeployed. Production, live billing, customer records, supplier approvals and the catalogue research branch were untouched.

## Results and changes

| Area | Evidence and outcome |
| --- | --- |
| Registration and VIN | Eight paired MotorWeb UAT samples across QLD, VIC and WA passed all 16 requests. Seven plates returned one candidate each. WA 60KBC returned two and the VIN identified one of them. Each VIN returned a single row belonging to its plate results. No exact engine field was available, so none qualified for verified engine-specific parts. |
| Lookup fixes | Use the supplied matching VIN for resolution. Reject mismatches, unresolved ambiguity, invalid characters and oversized VINs. Normalise case and reject extra empty lookup arguments. Browser tests used fixtures for network responses. |
| Fitment | Removed approximate year and model scoring that could map a 2000 S3 to 2007–12. Missing or ambiguous identifying evidence falls back to vehicle information only. Legacy catalogue checks now require explicit in-stock status, matching variant and explicit conditions. Invalid years fail closed. No supplier records were changed. |
| Factory airbox | Only the exact staging fixtures PILOTGT and PILOTGTS in VIC for 2015 Toyota 86 GT and GTS respectively, FA20D coupe, receive the test exception. Tests cover altered identity and metadata, unverified or modified vehicles, unavailable stock and unapproved parts. An ordinary vehicle matching the model alone cannot qualify. |
| Paid AI reports | Earlier staging verification covered the two existing A$1.10 single-build Stripe sandbox purchases, genuine AI generation, consumed entitlements and My Garage saves. The K&N 33-2300 parts estimate of A$107.99 is separate from the report price. This release ran simulated checkout and AI responses with actual validation and catalogue logic. Tests cover unpaid, over-budget, wrong variant, repeat use, account isolation, subscription expiry and cancellation. No additional payment or paid generation was initiated. Startup checks alone do not establish a fresh end-to-end purchase. |
| Payment UI | Clear stale checkout state on edits, ignore delayed replies, require matching positive confirmation, validate Stripe destinations and keep status visible. Browser tests isolated all external services. |
| Performance and costs | Fixed parsing of ungrouped amounts such as $1200–2500. Use the highest applicable gain range without stacking and round after conversion. The S3 fixture at 213 kW gives about 286 hp and +29–71 hp at 10–25%. Six modifications yielded A$10,175 fitted. Quote-only options are labelled and excluded from numeric budget matches. These are estimates without dyno validation. |
| Garage and sharing | Fixed premature load actions and overlapping removal handlers, preserved year and body through saved and shared builds, and prevented custom settings carrying over to another vehicle. Tested local save, reload, removal and bike restoration. Local storage and authenticated report storage are separate. |
| Visual Garage | Added stock and modified views for wrap, tyres, brakes, suspension and exhaust. The generic coupe illustrates selected systems only. It cannot validate clearances, appearance on a specific car or physical fitment. |
| Workshops | Search now uses suburb, state and postcode prefixes, avoiding accidental matches on phone numbers or service descriptions. Checked specialty, bike and state filtering, empty results, Enter handling and map links. GPS accuracy and external map results remain unverified. |
| Compatibility | All 18 HTML pages loaded in Chromium at 320, 390, 768 and 1440 pixels wide with no document overflow or uncaught page errors in the audit. Fixed mobile header, scrolling, touch controls and contrast. Checked menu dismissal, manual entry, reviews, Holley customisation, catalogue search, deep links and negative form validation. Local links and resource paths checked. No external form submissions. |

## Regression record

After code changes, 125 Python tests under tests and 14 at repository root passed. Node tests passed. All 28 JavaScript files checked for syntax passed. The committed browser audit runs 390 and 1440 pixels. An additional run used the same checks at 320 and 768. Reproduce from the repository root with Python, project dependencies, Playwright, Chromium and Node installed.

```sh
set -e
python -m unittest discover -s tests
python -m unittest discover
node --test tests/*.cjs
find frontend tools -name '*.js' -exec node --check {} \;
python tests/browser_audit.py
git diff --check
```

The separate opt-in command `python tests/uat_lookup_smoke.py` contacts MotorWeb UAT using only the predefined test samples. Key coverage includes tests/test_motorweb_audit.py, tests/test_staging_pilot_reports.py and tests/fitment-strict-years.test.cjs.

## Release decisions and remaining limits

1. Confirm the public offer and account flow before connecting the static site to checkout. The legacy public paywall points to a live API and displays A$5 one-off. The development build panel is unmounted and uses A$1.10 single or A$5 monthly in sandbox. No pricing or live routing was changed.
2. Provide a staging host for the complete frontend with isolated test integrations to exercise the deployed public journey. The build test service alone cannot establish that journey. Obtain an authoritative engine field or verified mapping before enabling engine-specific recommendations for the UAT samples.
3. Real Safari and physical device testing, external map navigation, supplier inventory freshness, external form delivery and the placeholder admin workflow remain outside the verified results. Production deployment requires separate approval.
