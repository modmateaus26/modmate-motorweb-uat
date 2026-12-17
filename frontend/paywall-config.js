/* Frontend switch for the A$5 build report. The API on
   api.shopthebuild.com.au has its own PAYWALL_ENABLED flag. Both must be
   on before Stripe Checkout can open. Checkout is a live one-off payment.
   Checkout is POST /api/create-checkout-session (returns url).
   Unlock status is GET /api/report-unlock?reportId= (returns unlocked).
   A return from Checkout also sends sessionId, and a saved proof, so a
   paid report can be confirmed again after the API restarts. */
window.PAYWALL_ENABLED = true;
window.PAYWALL_API_BASE = 'https://api.shopthebuild.com.au';
window.PAYWALL_PRICE_LABEL = '$5';
