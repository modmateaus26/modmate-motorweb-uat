(() => {
  const priceLabel = `Unlock full build report - ${window.PAYWALL_PRICE_LABEL || '$5'}`;
  const heading = document.querySelector('#reportPaywall h3');
  const unlockButton = document.getElementById('unlockReport');
  if (heading) heading.textContent = priceLabel;
  if (unlockButton) unlockButton.textContent = priceLabel;
  if (!window.PAYWALL_ENABLED) return;
  const api = String(window.PAYWALL_API_BASE || 'https://api.shopthebuild.com.au').replace(/\/$/, '');
  const panel = document.getElementById('reportPaywall');
  const status = document.getElementById('paywallStatus');
  const button = document.getElementById('unlockReport');

  function setLocked(locked) {
    document.body.classList.toggle('report-locked', locked);
    if (panel) panel.hidden = !locked;
  }

  async function isUnlocked(reportId) {
    if (!reportId) return false;
    const response = await fetch(`${api}/api/report-unlock?reportId=${encodeURIComponent(reportId)}`, {credentials: 'omit'});
    if (!response.ok) return false;
    const data = await response.json();
    return !!data.unlocked;
  }

  window.applyPaywall = async function () {
    const reportId = window.shopReportId || '';
    if (!reportId) {
      setLocked(false);
      return;
    }
    let unlocked = false;
    try {
      unlocked = await isUnlocked(reportId);
    } catch (error) {
      unlocked = false;
    }
    setLocked(!unlocked);
  };

  if (button) {
    button.addEventListener('click', async () => {
      const reportId = window.shopReportId || '';
      if (!reportId) {
        status.textContent = 'Look up a plate or VIN before unlocking a report.';
        return;
      }
      button.disabled = true;
      status.textContent = 'Opening secure checkout…';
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
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || 'Checkout could not start.');
        if (data.unlocked) {
          setLocked(false);
          status.textContent = '';
          button.disabled = false;
          return;
        }
        if (data.url) location.assign(data.url);
      } catch (error) {
        status.textContent = error.message;
        button.disabled = false;
      }
    });
  }
})();
