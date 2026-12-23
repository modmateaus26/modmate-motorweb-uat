# Production audit follow-up

See [production checklist](PRODUCTION_RELEASE_CHECKLIST.md) for open gates. The staging audit remains on staging-checkout-eligibility-fix.

- Production schema applied. Clean restart confirmed with the normal role. The public API reported MotorWeb active and database startup successful. No managed database firewall write was available through the connector and no scoped token was supplied. Empty trusted sources remain a blocker.
- The initial backup predates the migration. Verify a later backup and recover in isolation before opening sales. The local PostgreSQL drill cannot establish hosted recovery.
- All 40 API tests passed including simulated database trusted-source changes. No new paid AI requests or payments.
- Public frontend e6ead3c and customer candidate 1f7a341 include preview-only apparel. The sleeve-print hoodies have proposed fabric specifications pending samples. Trackies use only a thigh emblem. Jeans, leggings and cargos each have a single waistband wordmark. No fulfilment or stock is assumed.
- Sales remain blocked pending provider credentials, production fitment evidence, hosted access isolation, payment recovery, customer reconciliation and the remaining operational and legal checks.

## AI commercial release follow-up

Public frontend ae2e444 now advertises only the approved future offers. The legacy browser purchase action was retired while proof restoration remains. Merchandise requires separate sample approval. No API cutover or subscription changes.

The production account route returned 404. Production configuration lacked Auth0, AI model access, confirmed MotorWeb fields and reviewed inventory. No usable documentation or fitment data was found in the connected searches. Managed database access rules remained empty. The latest listed backup preceded schema migration. No hosted recovery or payment redelivery evidence was obtained.

API tests passed 41/41. The simulated account journey passed at four widths in Chromium, Firefox and WebKit. WebKit used local shared libraries and the Playwright dependency precheck was bypassed after checking the missing graphics library loads. The isolated PostgreSQL restore and application smoke test passed using the updated sources on the cached release image. Live provider costs were not incurred or measured.

## Database access update

DigitalOcean returned one trusted source matching the production app ID. The API remained running. Its database flag reflects startup only, so a fresh connection check remains pending. This supersedes the empty access list reported above.

## Auth0 configuration follow-up

DigitalOcean deployment created 23 December 2026 at 17:46 UTC became ACTIVE on d3be942 with all three Auth0 variables set as encrypted runtime secrets. Health confirmed successful database startup after the trusted-source restriction. Account routes remain undeployed (/builds returned 404). Hosted login is unverified.

## Closed account release 9877d36

Production OpenAI settings are encrypted at runtime. No generation call made. The first account rollout rolled back on invalid domain. Corrected the domain using the published Australian tenant issuer, preserving other secrets. The next deployment became active, database startup passed, /builds served closed sales and /api/builds returned 401 signed out. Auth0 rejected a placeholder client ID on the hosted redirect. Re-enter the production client ID and corresponding secret through DigitalOcean and rerun tests/hosted_accounts.py. Confirm the OpenAI key and model were entered as actual values. No paid purchases enabled.

## Auth0 redirect verified

DigitalOcean deployment created 23 December 2026 at 18:19 UTC reached ACTIVE. tests/hosted_accounts.py passed on production including the database startup check, signed-out denial, closed checkout, callback target, PKCE and hosted login form. This resolves the prior client ID error. No credentials were submitted and token exchange remains untested.

## First production sign-in

Owner screenshot confirms the signed-in My builds page with purchases closed. An independent signed-out request returned HTTP 401. No paid report or account isolation was tested by this sign-in.

## Production logout correction ec286a2

Reproduced the rejected form POST in Chromium. Same-origin referrer policy restored the expected Origin while retaining server checks. Local session revocation and reload passed in Chromium, Firefox and WebKit. All 42 unit tests and 12 browser regression cases passed. Production smoke test in a fresh signed-out browser returned 303 to the signed-out account page. Owner logout and re-login still need confirmation.

## Owner logout retest

Owner confirmed production sign-out, re-login and Recover purchases without error after ec286a2. No purchased report was present. Paid recovery and two-account isolation still require separate evidence.

## Commercial audit follow-up

See [commercial audit](COMMERCIAL_AUDIT.md) for production AI check results, regression evidence and remaining launch gates. Verified normal startup after temporary command removal. Sales and merchandise remain closed.

## Commercial candidate follow-up

46 Python tests passed including interrupted payment recovery, exact combination selection, invalid review rejection, account access and server pricing. Twelve offline browser journeys and three logout checks passed across Chromium, Firefox and WebKit. Customer site 3e73780 passed 18 pages at four widths. Isolated PostgreSQL 17 restore, restored account assets and login redirect passed with sales closed using updated source over cached dependencies. Authlib emits a deprecation warning for authlib.jose ahead of version 2. The dependency is pinned below 2 pending migration. See COMMERCIAL_AUDIT.md for remaining hosted and inventory checks.

### Sandbox redelivery confirmed on 23 December 2026 UTC

Stripe Workbench showed HTTP 200 for the automatic PILOTGT single checkout at 23:18:54 and manual resends at 23:22:29 and 23:22:34. Render logged the same signed checkout.session.completed fingerprint a0ff902da4ee99e4 at all three times. The initial checkout displayed one report available. All 10 pilot payment tests passed locally. The staging database blocks external read-only queries, so the post-replay credit count remains unverified. Leave network restrictions intact. This exercise did not simulate automatic retry after failure or test production.
