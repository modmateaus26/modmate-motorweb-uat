# ShopTheBuild Australia commercial release

23 December 2026. Launch approved by the owner. **Infrastructure deployed. Commercial launch blocked.** Production serves https://www.shopthebuild.com.au/ from frontend-site ae2e444 and https://api.shopthebuild.com.au/ from production-au ec286a2. Both branches deploy automatically. Do not promote the synthetic pilot or replace the DigitalOcean app spec with the repository template. The template lacks active settings.

## Database status on 23 December 2026

- The owner approved one US$15/month single-node Sydney PostgreSQL database. DigitalOcean reports one online PostgreSQL 17 cluster, shopthebuild-production-syd, one db-s-1vcpu-1gb node, 10 GiB storage, and an initial backup at 12:03:09 UTC. The backup predates customer data. No additional database or restore service was purchased.
- The production App Platform service now uses the managed build-db binding, defaultdb, role stb_builds and BUILD_DATABASE_URL. The API confirmed a verified TLS connection as the normal role. The app must never use doadmin. Its database readiness check is separate from legacy MotorWeb health.
- Applied ops/build_schema.sql in defaultdb and removed the temporary migration configuration. The normal stb_builds role passed startup and the public API returned build_database_ready_at_start=true. DigitalOcean confirmed a single trusted source matching the production shopthebuild-motorweb app on 23 December 2026 at 17:28 UTC. The subsequent 17:46 UTC deployment became active and reported successful database startup.
- A local PostgreSQL 17 drill using this script, a dedicated synthetic TLS certificate and the non-admin role passed pg_dump, pg_restore, entitlement checks and API startup. A real managed-backup restore remains outstanding. DigitalOcean lists the initial backup but restoring to a second paid cluster has no budget approval.
- Live Stripe reported zero PaymentIntents and two inactive, unpaid Checkout Sessions in the connected account at the time of the database binding. Recheck immediately before opening sales. That snapshot cannot establish historical customer access on other services.

## Verified

- [x] Production base 126d816 received only the database readiness changes f523761 and d3be942. Public health reported MotorWeb active. All 17 non-admin HTML routes on the public frontend matched f61bf5c and returned HTTP 200. The old wording was subsequently removed in ae2e444.
- [x] In live Stripe, created and retrieved two active one-time AUD prices. Lookup keys stb_au_single_once_v1 and stb_au_unlimited_once_v1 correspond to 110 cents and 500 cents. No subscription, payment link, charge, expiry or renewal. Existing Stripe products and purchases were not modified. The existing live endpoint receives checkout.session.completed at /api/stripe/webhook. Access to real production Checkout, account reconciliation and redelivery has not been proved by price reads.
- [x] Commercial API code b32e402 on release/verified-builds. Customer frontend ae2e444 on release/customer-site. The API keeps the legacy unlock and webhook paths. The new application uses different tables for paid orders and stored reports, and does not infer ownership of old purchases. The two versions have separate recovery interfaces.
- [x] 42 Python tests, 12 account browser cases in Chromium, Firefox and WebKit, and 18 customer pages at 320, 390, 768 and 1440 pixels in Chromium passed locally. Browser tests simulate identity, vehicle, AI and Stripe providers. The commercial release initially limits a report to one independently approved part. No multi-part compatibility is inferred.
- [x] Docker build and non-root imports passed. A Cloud CA bundle was mounted for the dependency download only after the ordinary build failed TLS verification. Authlib warns that its JOSE interface is deprecated. The dependency is pinned below major version 2. Plan migration before upgrading.
- [x] Isolated PostgreSQL 17 dump and restore passed with synthetic purchases, saved reports, account separation, single-use consumption and repeat unlimited generation. Run bash tests/restore_drill.sh IMAGE with the built API image and postgres:17-alpine available locally. The drill also started the API container against the restored database with sales closed. Account assets, anonymous denial, closure of legacy checkout and the Auth0 redirect with PKCE passed. No provider login was performed. The script has no connection to customer databases.

## Required before opening sales

1. Complete production restore verification above. The upgraded Render database belongs to staging. Its expiry is now unset. The daily job runs at 15:00 UTC and last succeeded at 11:19:30 UTC on 23 December. Its command checks HTTP 202 acceptance only. Inspect the completed export, retention, encryption and storage, then restore into a separate environment and reconcile purchase and report counts. Record elapsed restore time, maximum data loss and the process for post-snapshot payments. Never restore over a live ledger.
2. Preserve current Stripe and MotorWeb settings and the legacy proof secret. Confirm the existing production credentials can create and retrieve Checkout Sessions including expanded line items. Preserve the managed BUILD_DATABASE_URL binding and verified CA. Verify the saved runtime secrets AUTH0_DOMAIN, AUTH0_CLIENT_ID and AUTH0_CLIENT_SECRET through hosted sign-in, callback https://api.shopthebuild.com.au/callback and logout return https://api.shopthebuild.com.au/builds. AI_BUILD_MODEL and OPENAI_API_KEY are encrypted runtime settings. Verify actual values and permissions before enabling AI_BUILD_ENABLED with monitored costs. No credentials go into Git. Do not buy services or use pilot database records for real sales.
3. Confirm MotorWeb's exact XML semantics for VIN, engine, transmission, drivetrain and vehicle variant. Only then set BUILD_PROVIDER_FIELDS_CONFIRMED=true. Supply reviewed private BUILD_APPROVED_INVENTORY with factory and parts arrays per engine_evidence.py and commercial.py. Protect records containing VINs. Verify current vehicle condition, road evidence, independent fitment, modes, stock, price and state applicability. Neither pilot Toyota nor the pre-oiled K&N filter has production clearance. No qualifying records were supplied.
4. Rehearse on an isolated commercial test instance using test credentials and test prices. Keep the production adapter restricted to live mode. Prove decline, cancellation, delayed confirmation, missed return, signed replay, independent customer accounts, login after logout, browser changes, refunds and service restart with a real provider. Card-only checkout is configured. Add and verify delayed success delivery before adding asynchronous payment methods. Review disputed purchases manually until an approved dispute workflow exists.
5. Check legacy customer access across restarts before cutover. Existing unpersisted in-memory records need reconciliation with saved purchase proofs and Stripe history. Record backups and an inventory of paid reports without disclosing personal data. Verify support routing, refund handling, Australian Consumer Law disclosures, taxes, privacy retention, overseas processing and registration reassignment. Finish physical mobile device, performance, security and accessibility checks.
6. API deployed with sales closed. BUILD_ACCOUNTS_ENABLED=true mounts /builds and disables new legacy checkout. LEGACY_CHECKOUT_CLOSED=true independently disables the old checkout. Coordinate that change with frontend publication. Preserve existing account reads and the original webhook. Once dependencies and test evidence are in place, publish the frontend and enable BUILD_SALES_OPEN=true. Check the public domain, sign-in, eligibility refusal, both exact offers and previously purchased access. Do not make a real test charge without expenditure approval.

## Rollback

Set BUILD_SALES_OPEN=false first, retaining account reads, recovery and webhook processing. Keep LEGACY_CHECKOUT_CLOSED=true. Stop new sales for any wrong charge, account leakage, lost credit, unsafe fitment, database failure or provider mismatch. Before any new commercial payments, the recorded earlier website and API versions are fallback references, subject to the legacy price conflict. After receiving commercial payments, rolling back to the earlier API alone would remove their handler. Retain the compatible reconciliation service and ledger, preserve all proof secrets, and reconcile each Stripe order before reopening. Do not replay a consumed credit or erase newer payments.

## Current public handover

- [x] Public frontend ae2e444. Checked the deployed homepage, merchandise, legacy proof handler, privacy and terms against the release files. AI checkout links remain withheld during account verification. No new legacy checkout is initiated by this frontend. The production service now has LEGACY_CHECKOUT_CLOSED enabled.
- [x] Stripe live one-time AUD prices matched both identifiers and amounts. The enabled endpoint subscribes to checkout.session.completed. The live account returned no PaymentIntents in the latest check. No payment or webhook resend was initiated.
- [x] Recovery now checks three pending orders per request and continues on the next request. Seven simulated orders tested. Isolated PostgreSQL restore and startup passed again. The managed backup listed predates schema setup.
- [ ] Once the dependencies above are verified, restore the account links on the homepage and update the availability text in terms, privacy and site tests together. Keep merchandise closed pending owner sample approval. Reconcile any legacy payment proofs before restarting the original service.

- [x] Auth0 accepted the updated client ID and displayed the hosted form. Signed-out account reads returned 401 and sales remained closed.
- [x] Owner screenshot shows a completed hosted sign-in to My builds with purchases closed.
- [ ] Verify second-browser access and independent customer isolation with a paid test record. Confirm OpenAI access separately.

- [x] Production logout form fix ec286a2. Empty-session form submission returned 303 to /builds. Owner confirmed sign-out, re-login and Recover purchases without errors on an empty production account. Paid recovery remains unverified.

## Commercial decision

- [x] Production key returned a valid synthetic selection. Normal command restored.
- [ ] Resolve the remaining [commercial audit gates](COMMERCIAL_AUDIT.md) before publishing purchase links.

## Candidate checks after the commercial audit

- [x] Show order reference, item prices and budget, and clarify account storage and support instructions on release branches.
- [x] Confirm failed recovery batches retry and rejected combinations retain access in offline tests.
- [x] Rehearse isolated PostgreSQL 17 restore and restored application startup.
- [ ] Verify reviewed real combinations and costs with the production model before opening sales.
- [ ] Confirm current managed backup, hosted payment recovery and two-account isolation. Complete other outstanding audit gates before deployment.

- [x] Sandbox pilot automatic delivery and two manual resends returned HTTP 200 for the same signed completion event.
- [ ] Verify the hosted credit count after replay, automatic retry after failure and separate commercial ledger behaviour.
