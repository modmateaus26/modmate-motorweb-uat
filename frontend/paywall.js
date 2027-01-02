/* Existing reports only. New purchases require the account-based checkout. */
(() => {
  const api = String(window.PAYWALL_API_BASE || 'https://api.shopthebuild.com.au').replace(/\/$/, '');
  const soonLabel = 'View report details';
  const liveLabel = 'Check existing access';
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
    window.shopReportConfirmStarted = false;
    const url = new URL(location.href);
    if (url.searchParams.has('report')) {
      url.searchParams.delete('report');
      url.searchParams.delete('session_id');
      history.replaceState(history.state, '', url);
    }
    hooks().forEach(el => { el.textContent = liveLabel; });
    setStatus('');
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

  function sessionFromPage() {
    try { return new URLSearchParams(location.search).get('session_id') || ''; } catch (error) { return ''; }
  }

  function storedUnlock(reportId) {
    try {
      const raw = localStorage.getItem(`shopthebuild-unlock-${reportId}`);
      const saved = raw ? JSON.parse(raw) : null;
      if (!saved || typeof saved !== 'object') return {};
      return {
        sessionId: typeof saved.sessionId === 'string' ? saved.sessionId : '',
        proof: typeof saved.proof === 'string' ? saved.proof : ''
      };
    } catch (error) {
      return {};
    }
  }

  function saveUnlock(reportId, sessionId, proof) {
    if (!reportId || !sessionId || !/^[0-9a-f]{64}$/.test(proof || '')) return;
    try {
      localStorage.setItem(`shopthebuild-unlock-${reportId}`, JSON.stringify({sessionId, proof}));
    } catch (error) {}
  }

  async function isUnlocked(reportId) {
    const saved = storedUnlock(reportId);
    const sessionId = sessionFromPage() || saved.sessionId || '';
    const params = new URLSearchParams({reportId});
    if (sessionId) params.set('sessionId', sessionId);
    if (saved.proof) params.set('proof', saved.proof);
    const response = await fetch(`${api}/api/report-unlock?${params}`, {credentials: 'omit'});
    if (!response.ok) return false;
    const data = await response.json();
    if (reportId !== window.shopReportId || data.unlocked !== true) return false;
    saveUnlock(reportId, data.sessionId || sessionId, data.proof || saved.proof);
    return true;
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

  function showNotUnlocked() {
    document.body.classList.add('report-locked');
    showExplainer();
    setStatus('Access could not be confirmed. If you already paid, contact hello@shopthebuild.com.au before trying again.');
  }

  window.shopConfirmPaidReport = function (reportId) {
    const id = rememberReport(reportId || restoreReportId());
    if (!id || window.shopReportConfirmStarted) return;
    window.shopReportConfirmStarted = true;
    const fromCheckout = !!sessionFromPage();
    if (!fromCheckout) {
      isUnlocked(id).then((unlocked) => {
        if (id !== window.shopReportId) return;
        if (unlocked) {
          markUnlocked();
          setStatus('Report unlocked.');
          return;
        }
        showNotUnlocked();
      }).catch(() => { if (id === window.shopReportId) showNotUnlocked(); });
      return;
    }
    setStatus('Confirming the payment…');
    pollUnlock(id).then((unlocked) => {
      if (id !== window.shopReportId) return;
      if (unlocked) {
        markUnlocked();
        setStatus('Report unlocked.');
        return;
      }
      showNotUnlocked();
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
    // Wait for confirmation before displaying a paid report.
    document.body.classList.add('report-locked');
    let unlocked = false;
    try {
      unlocked = await isUnlocked(reportId);
    } catch (error) {
      unlocked = false;
    }
    if (reportId !== window.shopReportId) return;
    document.body.classList.toggle('report-locked', !unlocked);
    if (panel) panel.hidden = unlocked;
    if (unlocked) markUnlocked();
    else hooks().forEach(el => { el.textContent = liveLabel; });
  };

  async function checkAccess(button) {
    const reportId = restoreReportId();
    showExplainer();
    if (!reportId) {
      setStatus('Look up the car first to check an existing purchase.');
      return;
    }
    button.disabled = true;
    try {
      await window.applyPaywall();
      if (reportId !== window.shopReportId) return;
      if (document.body.classList.contains('report-locked')) showNotUnlocked();
      else setStatus('Report unlocked.');
    } finally {
      button.disabled = false;
    }
  }

  hooks().forEach((el) => {
    el.addEventListener('click', (event) => {
      event.preventDefault();
      checkAccess(el);
    });
  });

  const returnedId = restoreReportId();
  let returnedFromCheckout = false;
  try { returnedFromCheckout = new URLSearchParams(location.search).has('report'); } catch (error) {}
  if (returnedFromCheckout && returnedId) window.shopConfirmPaidReport(returnedId);
})();
