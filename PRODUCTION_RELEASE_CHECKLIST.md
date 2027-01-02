# ShopTheBuild Australia | Release decision

**Hold production.** This branch contains a sandbox pilot for two synthetic Victorian Toyotas. It must never be deployed directly as the customer billing service. Owner approval is required after the open gates below have evidence.

## 23 December 2026 staging review

**Do not release.** See the [current audit](AUDIT_PROGRESS.md) for measured results. The signed-off scope below concerns the sandbox only. Older deployment and test counts are historical.

- [x] Preserve existing report recovery in the static candidate. Remove the old A$5 single-report purchase action. Show both planned offers and state new checkout is unavailable there. The pilot uses single A$1.10 and unlimited A$5 per registration and state, both once.
- [x] Check anonymous denial, local account separation, browser recovery with fake providers, SQLite restore, duplicate handling and replay after consumption. Preserve old reports and display the Victorian filter warning on retrieval.
- [ ] Replace or independently clear the oiled filter before real road recommendations. Record the applicable registration authority decision, installed intake, sensors, emissions and supporting modifications. Validate interacting parts and goal restrictions independently of model output. Keep real vehicle sales closed until the Australian identity and fitment gates below pass.
- [ ] Validate the actual production frontend and backend together. The static candidate only checks previous purchases. The deployed public website and legacy API were not changed. Test real checkout pricing, receipts and access on the intended release artifact.
- [ ] Approve the privacy data map, retention and deletion schedule, overseas recipients and locations, complaint handling, operator details, terms, refund and dispute workflow, tax and transfer rules. Test support delivery, refunds and entitlement reconciliation. The draft notices alone do not close this gate.
- [ ] Protect the staging data before Render's reported 18 January 2027 expiry. Verify automated encrypted backups, restore to a separate PostgreSQL instance, reconcile per-order counts and recovery after the snapshot, confirm revoked sessions stay revoked, and measure recovery time and data loss against agreed objectives. Record the production image, responsible operator and incident contacts. A restart is insufficient.
- [ ] Complete independent security review, log redaction, abuse and load controls, accessibility, actual iOS Safari and Android hardware testing, and representative mobile-network performance testing. Keep billing disabled pending production approval.

## Signed-off scope

- [x] A$1.10 once for one AI report. A$5.00 once for unlimited reports on one registration and state, without renewal or expiry. Other vehicles require separate purchases.
- [x] Separate test keys, test-only checkout, no merge, no subscription migration, no supplier changes.
- [x] Local verification of payment ownership, session expiry, duplicate events, delayed success, exact AUD amount, one-use redemption and durable access. These checks use controlled provider responses.
- [x] Signed-out hosted pilot checked in Chromium at 320, 390, 768 and 1440 pixels. This does not establish Safari, touch hardware or full public-site readiness.

- [x] Signed unpaid expiry matched the Stripe event fingerprint on staging 03295fe. The endpoint also subscribes to completed and delayed success. Paid event delivery and retries remain open.
- [x] Two existing paid sandbox orders reconciled at exactly 110 and 500 AUD cents. One genuine GT report and two genuine GTS reports persisted through a Render restart. PostgreSQL confirmed one history row per order and the correct access state.
- [x] The configured model returned the approved part for each variant. See [token usage and costs](AUDIT_PROGRESS.md). The cumulative estimate for 20 calls is A$0.00644 against A$1.00 authorised.

## Required evidence before approval

| Gate | Acceptance evidence | Owner |
| --- | --- | --- |
| Stripe sandbox | Verify signed paid delivery, automatic retries and manual redelivery at the destination. Keep test and live destinations separate. | Payments |
| Real Checkout | Finish hosted decline, cancellation, delayed-payment and replay tests. Keep redacted receipts and event references. Confirm no duplicate charges or unexpected subscriptions. | Payments and QA |
| Recovery | On a dedicated test account, log out, sign back in, change browser, then restart staging. Verify Garage, order history and no new payment for the same unlimited registration. Check another account and registration receive no access. | QA |
| AI | Record provider rates, supported model, token counts, invoice reconciliation, rate limits, outage recovery and spend alerts. Confirm interactive report delivery for both offers in the signed-in browser. Evaluate long-run cost distribution for unlimited users. | Engineering and finance |
| Identity | Authorised Australian VIN-specific manufacturer record and documented provider fields for year, make, model, variant, engine, body, transmission and drivetrain. Resolve ambiguous registration and plate reassignment before selling access. | Vehicle data |
| Fitment | Independently verify stock, supplier approval, pricing date, fitment evidence, compatible combinations and supporting parts. No pilot fixture or assumed airbox on real vehicles. No advertised gains without evidence. | Catalogue |
| Customer website | Confirm the release artefact, public pricing, tax receipts, returns, registration-transfer policy, accessibility, mobile Safari and desktop compatibility. Check every public route separately from this pilot. | Product |
| Privacy and operations | Verify identity-provider redirects, account isolation, least-privilege credentials, backup restore, retention and deletion rules, query-string redaction, alerting and incident contacts. Define refund and dispute handling before launch. | Operations |
| Approval | Record exact release SHA, previous known-good production release, approvals, change window and rollback lead. No activation without explicit owner approval. | Owner |

## Sandbox runbook

**Current status.** Do not buy these two offers again. The existing paid events are `evt_1UpblZ3sSZJFVDmqWsHOz0w6` and `evt_1Upbm43sSZJFVDmqlCwuu5cc`. The authorised sandbox operator can try [Stripe event redelivery](https://docs.stripe.com/webhooks#manual-retries) to `we_1UpbxH3sSZJFVDmqFtNnlWjh`. The service key lacks event resend permission. Check both the Stripe response body and the server log. A CLI exit code alone does not prove delivery. Confirm access in a separate browser profile using the same identity. If Stripe cannot redeliver events created before this destination, use a fresh isolated sandbox test case with explicit approval for any additional generation cost.

1. Use the matching **sandbox** in Stripe Workbench. Check for an existing endpoint before creating one. URL `https://shopthebuild-build-staging.onrender.com/stripe-test/webhook`. Subscribe to `checkout.session.completed` and `checkout.session.async_payment_succeeded`.
2. For disaster recovery only, restore the staging service's `STRIPE_TEST_WEBHOOK_SECRET` from that destination via Render's secret settings. Do not use a CLI listener secret, API key or live endpoint secret. Do not paste the value into source, logs, chat or screenshots. Redeploy the tested staging SHA and verify the readiness flag.
3. Use a dedicated account at [build staging](https://shopthebuild-build-staging.onrender.com/). Review current entitlements first. Never repeat a paid checkout just to restore access. Use Stripe's published test payment methods only. Abort if the account, currency, environment or amount differs.
4. Verify each scenario against the same order, signed delivery, persisted report and Stripe test history. Reconcile current provider state before retrying an interrupted session.

| Scenario | Expected result |
| --- | --- |
| PILOTGT VIC single | One A$1.10 payment, one saved report, no second redemption even after an event replay. |
| PILOTGTS VIC unlimited | One A$5 payment, multiple saved reports, no expiry. Switching browsers and restarting the service cannot trigger a new payment. |
| Cancel, decline, pending and expiry | No access until verified payment. Resume an open checkout or confirm expiration before retrying. |
| Delayed payment and replay | Accept only paid sessions. Re-deliver the signed event. One purchase remains and a used single stays used. |
| Missed redirect | Close the checkout page after payment. Return to the same account and registration. Reconcile the stored session without opening a new order. |
| Provider outage | No missing or duplicate Garage entry. Do not consume an entitlement until a valid report is stored. |

## Rollback and reconciliation

- Stop the rollout for any wrong charge, replayed single credit, lost unlimited access, cross-account exposure, unsafe fitment, webhook backlog or unexpected AI spend. Pause new checkout at the service edge. Preserve signed event delivery and read access where safe. If the entire service must stop, track failed deliveries for replay.
- For this staging change, use Render's deploy history on **shopthebuild-build-staging** only. The immediate pre-review fallback is bee9a93 on dep-dclg2re1egvs73bpt9bg. Keep checkout paused because that version lacks the latest warnings. An older clean fallback with recovery is `26f1d83` on deployment `dep-dclfvfdg1s2s73f2r64g`. The earlier pre-change code is `a95462379ccf496677253d01fd832986f86d6e50`, deployment `dep-dclfq4uc6qcc73d4dro0`. Do not roll back to temporary measurement or smoke-test commits. Preserve the secret configuration and PostgreSQL data. The recovery fix has no schema migration.
- For a future production incident, the authorised release lead must use the recorded previous **production** image and compatible configuration. Never promote the staging SHA or staging keys. Do not restore an old billing database over newer payments, delete orders, cancel existing subscriptions or roll back supplier approvals.
- Confirm health, identity-provider sign-in, anonymous denial, Garage reads and entitlement isolation. Reconcile missing or delayed events against Stripe using original order references. Replay only verified events. Resolve any ambiguous charges with the payments owner before reopening checkout. Record the incident timeline, affected counts and approval to resume.
