# Business Portal (PR #49) — release and operations

This changes the customer/business frontend plus a **separate, opt-in** intake module. It does not activate a hosted endpoint, change Stripe or Square, start subscriptions, or deploy anything.

## What is included

- The four requested listing choices use stable plan IDs. Founding Featured is A$49/month for the first six months, then A$79/month, limited to five approved founding applicants. Submission does not reserve a place or start billing. A Basic listing is free on approval; paid listings require the workshop's agreement and confirmed payment. No recurring billing or payment-link automation is introduced.
- The curated public directory supports approved paid tier sorting, paid placement disclosures, public phone/website/booking actions, and Premium logo/description/photos. The existing public dataset is unchanged. Only vetted opt-in records should enter it; set `approved: true` and `tier: "featured"` or `tier: "premium"` for a paid record, after any required payment confirmation. Use public, consented details and same-origin `/photos/` media. Founding Featured uses the same public tier as Featured. Do not copy private intake records to the public dataset. The promised monthly performance summary is removed until metrics and delivery are implemented.
- Contact types and entry links include suppliers, catalogue integration and advertising. Supplier intake asks for catalogue fitment evidence, AU pricing/stock and permission to use data and images, not credentials.
- Old workshop-listing links redirect directly and keep campaign parameters (`utm_*`, `gclid`, `fbclid`, `msclkid`), not checkout/session/proof parameters. Shared navigation has Business Portal links across the linked customer pages and article/retailer pages. Breakpoints are 1360px for the command deck, 1024px for article navigation.
- The first-party form flow only clears after a successful API receipt. Unconfigured or failed submissions are explicit; the email-draft alternative never reports a message sent or clears details. The newsletter retains its prior manual email flow.

## Local testing — no messages or payments

From the repository root:

```sh
python3 -m unittest -v test_business_intake
node tests/test_business_portal.js
python3 business_intake_preview.py --database /tmp/stb-business-qa.sqlite --port 8765
```

Open http://127.0.0.1:8765/business.html (or /contact.html) using **dummy details only**; the local server overrides the config to the local API, stores a receipt in SQLite, blocks outside network requests using CSP, and binds only to loopback. Do not use real personal information. The server does not run a notifier or make a checkout request. Stop it and remove the QA database when done.

Automated tests cover HTTP submission to localhost, repeated request IDs and duplicate content, persistence across process recreation, input validation, CORS, rate limits, notification failure/retry using an in-memory sender, 8 simultaneous founding approvals granting exactly 5 slots, and untouched existing route delegation. Node regression tests exercise actual HTML and scripts with a mock DOM and mock fetch, including desktop/mobile menu logic, directory filters/tier ordering/safe links, captcha-style honeypot/validation, contact category prefill, receipt errors and recovery, and existing report/merch checkout contracts. They are **not visual browser or real payment tests**.

## Before hosted activation — explicit approval required

1. Identify an isolated staging service / branch and its correct backend entrypoint. The static frontend branch has no deployed intake API. Do NOT merge to a production-connected branch or use the live API URL before a deployment is approved.
2. Add the intake module to that backend without replacing any checkout handlers. Use `wrap_business_intake(existing_app, create_intake_app(Store(database, rate_secret), allowed_origins))` to route only `/api/business-enquiries`. Set up a persistent PostgreSQL database (the existing psycopg-supported staging backend is a candidate, not modified here). Verify schema initialization, transaction locking and backup/restore on PostgreSQL; the local tests used SQLite.
3. Configure server-only `BUSINESS_INTAKE_DATABASE` and `BUSINESS_INTAKE_RATE_SECRET` (strong random secret, >=32 chars), and an exact staging frontend origin allowlist in the entrypoint. Use TLS. Rate limits use the WSGI `REMOTE_ADDR`; verify trusted proxy configuration and configure infrastructure abuse limits. CORS is not authentication. Never trust forwarded IP headers from arbitrary users.
4. Set `frontend/business-intake-config.js` to the verified **staging** API endpoint in the staging-only frontend. The source config stays disabled until verified. Restrict CORS to approved origins; verify that submissions, retries, failures, reference IDs, and unrelated checkout routes work. Test browser rendering at 320/390/768/1024/1360/1440px, keyboard navigation, actual mail-app fallback, and sandbox checkout only after separate approval. Never send a real workshop application or create live payment sessions as QA.
5. Internal notification delivery is an outbox, not automatic email from the HTTP request. With owner approval, configure `BUSINESS_SMTP_HOST`, `BUSINESS_SMTP_PORT` (STARTTLS, default 587), `BUSINESS_SMTP_USERNAME`, `BUSINESS_SMTP_PASSWORD`, `BUSINESS_SMTP_FROM`, and `BUSINESS_NOTIFICATION_INBOX`. Keep credentials server-side; approve the sender and recipient, test delivery to an agreed test inbox, and supervise a private worker invoking `python3 business_intake.py notify-one` until the queue is drained. It uses retry/backoff and leased claims with at-least-once delivery; repeated notifications can be recognised by the same reference. Notifications contain only reference and source, no personal application details. No SMTP call has been made.
6. Set database access restrictions, retention / deletion procedure, backups, operator review procedure, monitoring and notification worker schedule before allowing public submissions. Do not expose administrative commands via HTTP or write private application data to logs.
7. Private operator commands (same database environment variables): `python3 business_intake.py list`, `python3 business_intake.py show STB-...`, `python3 business_intake.py approve STB-...`. Only an authorised operator on a protected server should use them. Approval is an atomic allocation, never a charge or publication. If founding places are used up, leave the request pending and get explicit agreement to a new standard application; never silently upcharge. The six-month period starts with the agreed paid listing start date, not form receipt. Billing remains a separate owner-approved manual workflow.
8. Obtain owner approval of hosted staging test scope, inbox delivery, and final production release. Keep PR #49 in draft until the hosted checks and real visual verification pass.

## Payment boundary

No payment script, API URL, Stripe/Square configuration, existing entitlement, checkout key, live billing plan, customer data, payment link, or service setting is changed by this work. The wrapper delegates every other path exactly to the existing app.
