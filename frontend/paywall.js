/* $5 AUD build report.
   production-au (PR #6) shapes:
   - GET  /api/report-unlock?reportId= → {reportId, unlocked}
     POST to that path is 405. It does not start checkout.
   - POST /api/create-checkout-session
       body {reportId, successUrl, cancelUrl}
       → {reportId, sessionId, url} or {reportId, unlocked: true}
     Redirect to url. That url is the Stripe Checkout session.
   While PAYWALL_ENABLED is false, the button only opens the explainer. */
(() => {
  const api = String(window.PAYWALL_API_BASE || 'https://api.shopthebuild.com.au').replace(/\/$/, '');
  const soonLabel = 'Full build report ($5), coming soon';
  const liveLabel = `Unlock full build report — ${window.PAYWALL_PRICE_LABEL || '$5'}`;
  const explainer = document.getElementById('reportExplainer');
  const status = document.getElementById('paywallStatus');

  function hooks() {
    return document.querySelectorAll('[data-report-hook]');
  }

  function setStatus(text) {
    if (status) status.textContent = text || '';
  }

  function showExplainer() {
    if (!explainer) return;
    explainer.hidden = false;
    explainer.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  }

  if (!window.PAYWALL_ENABLED) {
    hooks().forEach((el) => {
      el.textContent = soonLabel;
      el.addEventListener('click', (event) => {
        event.preventDefault();
        showExplainer();
        setStatus('');
      });
    });
    return;
  }

  hooks().forEach((el) => {
    el.textContent = liveLabel;
  });

  const REPORT_KEY = 'shopthebuild-report-id';

  function rememberReport(id) {
    const reportId = String(id || '').trim();
    if (!reportId) return '';
    window.shopReportId = reportId;
    try { sessionStorage.setItem(REPORT_KEY, reportId); } catch (error) {}
    return reportId;
  }

  function forgetReport() {
    window.shopReportId = '';
    try { sessionStorage.removeItem(REPORT_KEY); } catch (error) {}
  }

  function restoreReportId() {
    let fromQuery = '';
    try { fromQuery = new URLSearchParams(location.search).get('report') || ''; } catch (error) {}
    let fromStore = '';
    try { fromStore = sessionStorage.getItem(REPORT_KEY) || ''; } catch (error) {}
    return rememberReport(fromQuery || fromStore || window.shopReportId || '');
  }

  window.shopRememberReport = rememberReport;
  window.shopForgetReport = forgetReport;
  window.shopRestoreReportId = restoreReportId;

  async function isUnlocked(reportId) {
    const response = await fetch(`${api}/api/report-unlock?reportId=${encodeURIComponent(reportId)}`, {credentials: 'omit'});
    if (!response.ok) return false;
    const data = await response.json();
    return !!data.unlocked;
  }

  function markUnlocked() {
    document.body.classList.remove('report-locked');
    const panel = document.getElementById('reportPaywall');
    if (panel) panel.hidden = true;
    hooks().forEach((el) => { el.textContent = 'Report unlocked'; });
  }

  async function pollUnlock(reportId) {
    const waits = [0, 1000, 2000, 3000, 4000];
    for (let i = 0; i < waits.length; i += 1) {
      if (waits[i]) await new Promise((resolve) => { window.setTimeout(resolve, waits[i]); });
      try {
        if (await isUnlocked(reportId)) return true;
      } catch (error) {}
    }
    return false;
  }

  window.shopConfirmPaidReport = function (reportId) {
    const id = rememberReport(reportId || restoreReportId());
    if (!id || window.shopReportConfirmStarted) return;
    window.shopReportConfirmStarted = true;
    setStatus('Confirming the payment…');
    pollUnlock(id).then((unlocked) => {
      if (unlocked) {
        markUnlocked();
        setStatus('Report unlocked.');
        return;
      }
      document.body.classList.add('report-locked');
      setStatus('Payment is still confirming. Refresh this page in a moment. Nothing else will be charged.');
    });
  };

  window.applyPaywall = async function () {
    const reportId = restoreReportId();
    const panel = document.getElementById('reportPaywall');
    if (!reportId) {
      document.body.classList.remove('report-locked');
      if (panel) panel.hidden = true;
      return;
    }
    let unlocked = false;
    try {
      unlocked = await isUnlocked(reportId);
    } catch (error) {
      unlocked = false;
    }
    document.body.classList.toggle('report-locked', !unlocked);
    if (panel) panel.hidden = unlocked;
    if (unlocked) markUnlocked();
  };

  async function startCheckout(button) {
    const reportId = restoreReportId();
    if (!reportId) {
      showExplainer();
      setStatus('Look up the car first. Checkout is tied to that lookup, and nothing is charged until Stripe opens.');
      return;
    }
    rememberReport(reportId);
    button.disabled = true;
    setStatus('Opening Stripe Checkout…');
    try {
      const response = await fetch(`${api}/api/create-checkout-session`, {
        method: 'POST',
        credentials: 'omit',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          reportId,
          successUrl: `${location.origin}${location.pathname}?report=${encodeURIComponent(reportId)}`,
          cancelUrl: location.href.split('#')[0]
        })
      });
      const data = await response.json().catch(() => ({}));
      if (data.unlocked) {
        markUnlocked();
        setStatus('This report is already unlocked. Nothing further is charged.');
        button.disabled = false;
        return;
      }
      if (data.url) {
        rememberReport(reportId);
        location.assign(data.url);
        return;
      }
      showExplainer();
      setStatus(response.ok
        ? 'Checkout did not return a payment link. Nothing has been charged.'
        : 'Checkout is not open yet. Nothing has been charged.');
      button.disabled = false;
    } catch (error) {
      showExplainer();
      setStatus('Checkout could not be reached. Nothing has been charged.');
      button.disabled = false;
    }
  }

  hooks().forEach((el) => {
    el.addEventListener('click', (event) => {
      event.preventDefault();
      startCheckout(el);
    });
  });

  const returnedId = restoreReportId();
  let returnedFromCheckout = false;
  try { returnedFromCheckout = new URLSearchParams(location.search).has('report'); } catch (error) {}
  if (returnedFromCheckout && returnedId) window.shopConfirmPaidReport(returnedId);
})();
