/* Command Deck layout helpers. Lookup, paywall and catalogue behaviour stay in their own scripts. */
(function () {
  /* Stripe returns to ?report=<id> and the reload clears window.shopReportId.
     Restore it here as well as in paywall.js, from that query or from the
     id saved in sessionStorage before checkout. */
  if (window.PAYWALL_ENABLED) {
    const key = 'shopthebuild-report-id';
    let fromQuery = '';
    try { fromQuery = new URLSearchParams(location.search).get('report') || ''; } catch (error) {}
    let fromStore = '';
    try { fromStore = sessionStorage.getItem(key) || ''; } catch (error) {}
    const reportId = String(fromQuery || fromStore || window.shopReportId || '').trim();
    if (reportId) {
      window.shopReportId = reportId;
      try { sessionStorage.setItem(key, reportId); } catch (error) {}
      if (fromQuery && typeof window.shopConfirmPaidReport === 'function') {
        window.shopConfirmPaidReport(reportId);
      }
    }
  }

  const exampleChange = document.getElementById('exampleChange');
  if (exampleChange) {
    exampleChange.addEventListener('click', () => {
      const plate = document.getElementById('regoNumber');
      if (plate) {
        plate.focus();
        plate.scrollIntoView({behavior: 'smooth', block: 'center'});
      }
    });
  }

  const showManual = document.getElementById('showManual');
  if (showManual) {
    showManual.addEventListener('click', () => {
      const tab = document.querySelector('[data-finder-tab="manual"]');
      if (tab) tab.click();
      const entry = document.querySelector('#manualPanel .vehicle-entry');
      if (entry) entry.open = true;
    });
  }

  const searchJump = document.getElementById('searchPartsJump');
  if (searchJump) {
    searchJump.addEventListener('click', () => {
      const catalog = document.getElementById('car-catalogue');
      const input = catalog && catalog.querySelector('[data-role="search"]');
      if (catalog) catalog.scrollIntoView({behavior: 'smooth', block: 'start'});
      if (input) window.setTimeout(() => input.focus(), 400);
    });
  }

  const saveBuild = document.getElementById('saveBuild');
  const liveSave = document.getElementById('liveSave');
  if (saveBuild && liveSave) {
    const sync = () => { liveSave.textContent = saveBuild.textContent; };
    sync();
    new MutationObserver(sync).observe(saveBuild, {childList: true, characterData: true, subtree: true});
    liveSave.addEventListener('click', () => saveBuild.click());
  }

  const exampleSave = document.getElementById('exampleSave');
  if (exampleSave) {
    exampleSave.addEventListener('click', () => {
      const results = document.getElementById('results');
      if (results && !results.classList.contains('hidden') && saveBuild) {
        saveBuild.click();
        return;
      }
      const plate = document.getElementById('regoNumber');
      const status = document.getElementById('regoStatus');
      if (status && !status.querySelector('button')) {
        status.textContent = 'Look up your vehicle, then add upgrades to save a build.';
      }
      if (plate) {
        plate.focus();
        plate.scrollIntoView({behavior: 'smooth', block: 'center'});
      }
    });
  }

  document.querySelectorAll('#report-banner a.btn-report').forEach((el) => {
    el.addEventListener('click', () => {
      el.setAttribute('aria-busy', 'true');
    });
  });

  document.querySelectorAll('[data-unlock-cta]').forEach((el) => {
    el.addEventListener('click', (event) => {
      const unlock = document.getElementById('unlockReport');
      const paywall = document.getElementById('reportPaywall');
      if (window.PAYWALL_ENABLED && unlock && window.shopReportId) {
        event.preventDefault();
        unlock.click();
        return;
      }
      if (paywall && !paywall.hidden) {
        event.preventDefault();
        paywall.scrollIntoView({behavior: 'smooth', block: 'center'});
      }
    });
  });
})();
