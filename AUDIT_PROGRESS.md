# ShopTheBuild Australia | Staging audit

## One-off pricing release from 9a81db7

**Current policy overrides earlier pilot notes below.** Single Build costs A$1.10 once for one report. Unlimited Builds costs A$5.00 once for the selected registration and state. It has no expiry, rebilling or generation count cap. A different vehicle needs a separate purchase. The previous offline offer configuration and monthly demo were retired. Legacy payment records and live subscriptions were left alone.

### Staging scope and release evidence

- Only branch `staging-checkout-eligibility-fix` in `modmateaus26/modmate-motorweb-uat` was updated. The new [pilot storefront](https://shopthebuild-build-staging.onrender.com/) shares the existing Render staging backend, PostgreSQL database and Auth0 configuration. No paid hosting resource was added. The complete public site, existing live checkout and supplier research branch remain separate.
- 9e70154 introduced the pilot storefront. Integration checks in bca487e and 8a393c3 exposed a Stripe HTTP 400 for the deprecated payment_method_types argument. b01b9e1 removed it. Render test deployment dep-dclfp5lg1s2s73f21qi0 created real Stripe sandbox sessions and read back both line items. The single session returned AUD 110 cents and the unlimited session returned AUD 500 cents. Both were one-time, unpaid, test-mode sessions. Both were immediately expired and confirmed expired. The checks used temporary isolated databases, with no user entitlements granted.
- a954623 removes the temporary smoke code. Render deployment dep-dclfq4uc6qcc73d4dro0 is live on that commit. The new application never initiates payments or AI generation at startup.
- Server-side prices use Stripe inline price data. A pending order is reused per account and Victorian registration with its order ID as the Stripe idempotency key. Cancelling returns to the pilot without granting access. An open session can be resumed. An expired session is retired. An unresolved creation older than 23 hours requires manual review to avoid another charge.
- Verification checks authenticated ownership or signed webhook, test mode, session and order references, payment status, offer, exact amount, currency, single quantity, one-time line item and unique payment intent. The stored order survives session revocation and service restart. Recovery requires the same authenticated identity. The active entitlement hides the purchase buttons and bypasses new checkout. Account-specific rate limits of two seconds between checkouts and ten seconds between reports are disclosed in the pilot.
- The app serves only the storefront and allowlisted assets, with no cross-origin credentials or wildcard CORS. Unauthenticated Garage, checkout and report requests returned HTTP 401. Login redirected to the identity provider. Health and session routes returned 200. Signed-out pages and account APIs use no-store. The review covers these functional controls only.

### Functional checks

- The final hosted signed-out page passed at 390 and 1440 pixels, including price visibility, disabled checkout, pilot selection, stock comparison, wheel changes, location search and document width. Local browser regression passed all 19 pages at 320, 390, 768 and 1440 pixels.

- `python -m unittest discover -s tests` passed 134 tests and root discovery passed 15. Node strict-year tests and JS syntax checks passed.
- `python tests/frontend_stage.py` runs the actual staging UI and WSGI handlers with offline payment and model transports at 390 and 1440 pixels. Both widths passed. The test clock advances between actions. A separate test checks rejection during the cooldown and recovery afterwards. Two simulated purchases saved three reports with a single unlimited charge. Tests also cover restart, other accounts, other plates, sign-out, expired, incomplete, duplicate, wrong amount and signed or altered webhook payloads.
- The hosted pilot offers GT and GTS synthetic VIC identifiers only. The lookup resolves server-owned exact fixtures. No public registration or VIN can acquire the airbox exception. [MotorWeb](https://www.motorweb.com.au/) lists NEVDIS, V-Facts and engine and transmission information. Exact Australian engine, drivetrain and transmission codes still require trusted provider fields and VIN-matched manufacturer records. The offline evidence check rejects absent or contradictory records. A manufacturer build sheet has not been obtained.
- The pilot currently limits generation to one verified catalogue option. This prevents unsupported combinations. Goal options cover best value, street, track and maximum safe performance. Recommendations include Australian parts prices, maintenance and fitment guidance. A part needs a reviewed kW range and evidence source before conversion to hp. No gain was invented for the test air filter.
- The Visual Garage is a generic illustrative coupe. Compare stock and custom wheel styles, colours, diameters, wraps, stance, skirts, spoiler and exhaust. These controls do not establish physical fitment or order parts. Reference photos are local browser object URLs, removed on demand and never sent to the server. Workshop search combines location and specialty tokens from the existing directory.
- Provider token counts are recorded without prompts or account identifiers. Run `python pilot_metrics.py --help` for the AUD calculator. Use actual input and output counts, applicable AUD rates per million and non-model costs. Its break-even count does not restrict access.

### External verification still required

The Stripe test webhook secret was absent at deployment. Configure a sandbox destination at `https://shopthebuild-build-staging.onrender.com/stripe-test/webhook` for checkout.session.completed and checkout.session.async_payment_succeeded, and supply its signing secret privately as STRIPE_TEST_WEBHOOK_SECRET on the existing staging service. The signed-in return flow independently retrieves and verifies the Checkout Session. No webhook is accepted without the secret.

The shared authenticated browser was unavailable. Paid completion, real webhook delivery, cross-device Auth0 recovery and genuine AI delivery on this revision remain outstanding. Previous releases' successful reports are historical evidence only. AI credentials were reported configured, but spending limits and provider rates were not verified. No fresh paid AI call was made in the audit.

---

## Historical audit entries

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

## Follow-up from 7ea215c | Isolated frontend and release checks

This entry supersedes the local browser coverage and staging prerequisites above. The earlier Render release record applies to the previous revision. No new hosted environment, deployment command, paid provider request or Stripe transaction was required for the follow-up.

### Reproduce the customer journey

Run `python tests/frontend_stage.py` from the repository root with Playwright and Chromium. On a desktop, add `--interactive` to try VIC PILOTGT or PILOTGTS. Closing the browser ends the demo and removes the temporary SQLite database. This is a single-user local test environment. It does not open a public listener.

The harness loads the website in an offline browser context with service workers blocked, rejects remote requests, overrides the live paywall configuration in memory and adds a pilot-only checkout panel. It uses a synthetic account and the real registration input, staging pilot identities, approved catalogue filter, order creation, reconciliation, AI selection validation, consumption and Garage storage. The browser panel and provider responses are simulated. Real sign-in, Stripe-hosted pages, webhook delivery, external AI output and a hosted frontend remain separate integration checks. No live payments or customer records were used.

| Offline scenario | Result at 390 and 1440 px |
| --- | --- |
| Unknown registration | No matching vehicle, checkout hidden |
| VIC PILOTGT | Selected the catalogue panel filter, simulated 110 AUD cents, saved one report and consumed the order |
| VIC PILOTGTS | Selected the GTS filter, simulated 500 AUD cents, generated two reports against one active registration entitlement |
| Persistence | Reload showed three saved reports. SQLite contained two orders. The other account had no reports and GT had no GTS subscription access. |
| Amount separation | Each report displayed part 33-2300 and A$107.99 in parts, independent of the access fee. |

The existing sandbox policy is A$1.10 for one report and A$5 **per month** for unlimited builds for one registration. The simulator uses a short synthetic active period for the renewal fixture. The offer switches in `tests/stage_offers.json` can enable or hide each plan. Amounts must match the server policy in `ai_build_policy.py`. Price drift stops the simulator. The existing sandbox Price IDs remain server-configured. The public A$5 one-off checkout is unchanged. Confirm the intended renewal terms before any public activation.

### Engine evidence and fitment

The [MotorWeb Australia product information](https://www.motorweb.com.au/) describes engine information. The UAT AutoDescription adapter projects six fields, omitting engine identifiers. Absence in the prior 16 projected responses does not establish what is available in the underlying XML. The [NHTSA vPIC documentation](https://vpic.nhtsa.dot.gov/api/) describes US Part 565 submissions and supports partial VIN decoding. Neither a partial decode nor a US-market match establishes an Australian vehicle's exact engine. No VIN was sent to a third-party decoder.

Run `python engine_evidence.py < approved-uat-sample.xml` locally with an authorised sample to count candidate fields without exposing their values. This checks direct XML fields only. Confirm the schema with MotorWeb. An engine serial number, displacement or free-text description cannot substitute for an engine code.

The offline comparison requires one reviewed Australian manufacturer record for the full VIN, document reference, matching make, model, year, variant, body and engine code. It assumes an independently trusted record source. No authoritative Australian build sheets were available. The comparison has no approval authority. Staging withholds engine verification for all ordinary UAT rows, including an unexpected raw engine field. Only the two existing exact VIC fixtures retain the airbox exception. Stock, approval and modification conditions remain in force.

### Defensive controls and usability

- Reconciliation checks the expected invoice identity, exact integer money and quantity, one matching price and a bounded provider response. Account and Garage storage failures return generic errors. Existing tests cover order ownership, consumption and subscription scope.
- Lookup requests cancel on edits and time out after 25 seconds. Requests suppress referrers and browser caching. Errors distinguish no match, throttling and timeouts. The UAT API caps query length. Registration and VIN lookup still uses query parameters. Before using real identifiers, confirm upstream access-log redaction and retention or migrate the provider contract to a protected request body.
- The Visual Garage displays the chosen vehicle, generic hatch, sedan, ute or coupe illustrations and a count of changes without visible geometry. Unsupported shapes use a generic coupe. These drawings cannot establish clearance or compatibility. Provider matches now also require body-style evidence.
- Mobile registration and manual entry fields use larger touch targets. The offscreen workshop image uses asynchronous decoding and low fetch priority. No production performance or real-device benchmark was taken.

### Final regression record

- `python -m unittest discover -s tests` passed 129 tests. Root discovery passed 15 more.
- `node --test tests/*.cjs`, JavaScript syntax checks and Git whitespace checks passed.
- `python tests/browser_audit.py` passed all 18 pages at 320, 390, 768 and 1440 pixels in Chromium. All four widths now run by default.
- `python tests/frontend_stage.py` passed both pilot journeys at mobile and desktop widths. No new hosted checkout or genuine AI request was made.

A hosted end-to-end release still needs an isolated deployment target with test-only integrations, approval before additional spending and confirmation of public billing terms. Exact non-pilot engine confirmation depends on independently verified Australian vehicle evidence. No production release or supplier changes were made.
