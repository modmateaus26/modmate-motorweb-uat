/* Frontend switch for the $5 AUD build report. Leave false until Shannon
   signs off. The API on api.shopthebuild.com.au has its own PAYWALL_ENABLED
   flag. Both must be on before Stripe Checkout can open. Stripe is test mode.
   Checkout is POST /api/create-checkout-session (returns url).
   Unlock status is GET /api/report-unlock?reportId= (returns unlocked). */
window.PAYWALL_ENABLED = false;
window.PAYWALL_API_BASE = 'https://api.shopthebuild.com.au';
window.PAYWALL_PRICE_LABEL = '$5';
