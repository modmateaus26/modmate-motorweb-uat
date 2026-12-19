# Customer reports on isolated staging

Use only the dedicated **shopthebuild-build-staging** Python service. The production Dockerfile and legacy checkout are unrelated. Keep this test service access restricted to testers because model calls can cost money.

* Back up any existing staging SQLite database before switching. Mount an isolated persistent disk at /var/data and set BUILD_DB_PATH=/var/data/build-staging.sqlite. Use one instance. Startup creates missing tables, including staging_checkouts, without dropping or rewriting existing rows. Anonymous smoke orders have no owner and cannot be imported automatically.
* Select branch `staging-customer-reports`. Keep the existing commands `pip install -r requirements.txt` and `gunicorn build_staging:application`. The database path defaults to /var/data/build-staging.sqlite. Check /health for garage-v1, mounted storage and checkout_configured. The latter checks settings only. Missing provider configuration blocks checkout while allowing storage verification.
* Use a staging Google OAuth web client with authorized JavaScript origin https://shopthebuild-build-staging.onrender.com and GOOGLE_CLIENT_ID. Configure only sandbox STRIPE_TEST_SECRET_KEY, STRIPE_BUILD_SINGLE_PRICE_ID (AUD 110 cents once), STRIPE_BUILD_MONTHLY_PRICE_ID (AUD 500 cents every month) and STRIPE_TEST_WEBHOOK_SECRET in the service secret store. Subscribe /api/build/webhook to checkout.session.completed, checkout.session.async_payment_succeeded, invoice.paid, customer.subscription.updated and customer.subscription.deleted. Stripe is queried again before each monthly build. Scheduled cancellation retains the paid period. Immediate cancellation blocks new builds. Saved reports remain available.
* Configure a dedicated capped staging model project with OPENAI_API_KEY, AI_BUILD_MODEL and AI_BUILD_ENABLED=true. Never reuse production resources. The demo registry and part are synthetic and provide no real fitment evidence.
* Open / with a test account. VIC STBTEST supports budgets from A$75. Other plates and lower budgets must fail before checkout. Reopen saved reports under My Garage. Revert the branch and start command together for rollback, retaining the staging disk.

## Offline checks

Run `python -m unittest discover -s tests` and `python -m unittest test_staging_payment_reconcile`.
Install Playwright for Python and run `python -m playwright install chromium` or set CHROMIUM to an installed executable. Run `python -m unittest test_staging_browser`. The browser test routes all requests locally and substitutes Google, Stripe and the model transport.
