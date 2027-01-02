(() => {
  'use strict';
  const reserved = new Set(['__proto__', 'prototype', 'constructor']);
  const textOK = s => s.length > 0 && /^[\p{L}\p{N} .,'’()\/+_–—-]+$/u.test(s) && !reserved.has(s.toLowerCase());

  function parseSpan(key) {
    const text = String(key);
    const nums = text.match(/\d{4}/g);
    if (!nums || !nums.length) return null;
    const start = Number(nums[0]);
    const open = nums.length === 1 && /[–—-]\s*$/.test(text);
    let end = nums[1] ? Number(nums[1]) : (open ? 9999 : start);
    if (end < start) { const swap = start; return { start: end, end: swap, open }; }
    return { start, end, open };
  }
  const norm = value => String(value || '').trim().toLowerCase().replace(/\s+/g, ' ');

  function catalogueMatches(mk, mo, yearNum, body, engineText, variant, provider) {
    const makeKey = Object.keys(vehicles).find(k => norm(k) === norm(mk));
    if (!makeKey || (provider && (!norm(engineText) || !norm(variant) || !norm(body)))) return [];
    const modelName = Object.keys(vehicles[makeKey]).find(k => norm(k) === norm(mo));
    if (!modelName) return [];
    const hits = [];
    for (const [yearKey, rec] of Object.entries(vehicles[makeKey][modelName])) {
      const span = parseSpan(yearKey);
      if (!span || yearNum < span.start || yearNum > span.end || rec[2]?.identityOnly) continue;
      const bodies = rec[2]?.bodyStyles || [];
      if (provider && !bodies.length) continue;
      if (body && bodies.length && !bodies.some(b => norm(b) === norm(body))) continue;
      if (engineText && norm(engineText) !== norm(rec[0])) continue;
      if (variant && norm(variant) !== norm(rec[2]?.variant || modelName)) continue;
      hits.push({ make: makeKey, model: modelName, yearKey, engine: rec[0], span });
    }
    // Overlapping years and badges require explicit selection in the planner.
    return hits.length === 1 ? hits : [];
  }

  function applyMatch(chosen, buildYear, body) {
    window.__shopApplying = true;
    window.__shopMatch = {
      buildYear,
      range: chosen.yearKey,
      make: chosen.make,
      model: chosen.model,
      engine: chosen.engine,
      body: String(body || ''),
      engineFamily: vehicles[chosen.make][chosen.model][chosen.yearKey][2]?.engineFamily || ''
    };
    const addOption = (el, value) => { if (![...el.options].some(o => o.value === value)) el.add(new Option(value, value)); };
    addOption(make, chosen.make);
    make.value = chosen.make;
    make.onchange();
    model.value = chosen.model;
    model.onchange();
    year.value = chosen.yearKey;
    year.onchange();
    engine.value = chosen.engine;
    window.__shopApplying = false;
    selectedMods.clear();
    runVehicle();
    return { matched: true, buildYear, ...chosen };
  }

  function identityFallback(mk, mo, yr, body) {
    const typedMake = mk;
    mk = Object.keys(vehicles).find(k => k.toLowerCase() === mk.toLowerCase()) || mk;
    if (!Object.hasOwn(vehicles, mk)) vehicles[mk] = Object.create(null);
    mo = Object.keys(vehicles[mk]).find(k => k.toLowerCase() === mo.toLowerCase()) || mo;
    if (!Object.hasOwn(vehicles[mk], mo)) vehicles[mk][mo] = Object.create(null);
    // Never borrow an existing single-year record when the engine or body conflicts.
    const key = String(yr) + ' · unverified';
    if (!Object.hasOwn(vehicles[mk][mo], key)) {
      vehicles[mk][mo][key] = ['User-entered vehicle — engine and application not checked', null, { bodyStyles: [body], identityOnly: true, manual: true }];
    }
    window.__shopMatch = null;
    window.__shopApplying = true;
    const addOption = (el, value) => { if (![...el.options].some(o => o.value === value)) el.add(new Option(value, value)); };
    addOption(make, mk);
    make.value = mk;
    make.onchange();
    model.value = mo;
    model.onchange();
    year.value = key;
    year.onchange();
    engine.value = vehicles[mk][mo][key][0];
    window.__shopApplying = false;
    selectedMods.clear();
    runVehicle();
    return { matched: false, make: mk, model: mo, yearKey: key, engine: vehicles[mk][mo][key][0], buildYear: Number(yr), outside: false, typedMake };
  }

  function matchMessage(result) {
    if (!result.matched) return `${result.buildYear} ${result.make} ${result.model} selected. Product fitment is not yet checked.`;
    return `${result.yearKey} ${result.make} ${result.model} selected. Factory years ${result.yearKey}. Confirm exact year, trim and part number before ordering.`;
  }
  window.shopMatchMessage = matchMessage;

  window.resolveShopVehicle = function (detail) {
    const mk = String(detail.make || '').trim();
    const mo = String(detail.model || '').trim();
    const yr = String(detail.year || '').trim();
    const body = detail.body || '';
    const engineText = detail.engine || '';
    if (!textOK(mk) || !textOK(mo)) return { ok: false, error: 'make' };
    if (!/^\d{4}$/.test(yr) || +yr < 1886 || +yr > new Date().getFullYear() + 1) return { ok: false, error: 'year' };
    const matches = catalogueMatches(mk, mo, +yr, body, engineText, detail.variant, detail.provider);
    if (matches.length) return { ok: true, ...applyMatch(matches[0], +yr, body) };
    return { ok: true, ...identityFallback(mk, mo, yr, body) };
  };

  document.querySelectorAll('.vehicle-entry').forEach(panel => {
    panel.querySelector('.use-vehicle').addEventListener('click', () => {
      const read = name => panel.querySelector(`[data-entry="${name}"]`).value.trim();
      const status = panel.querySelector('.entry-status');
      const body = read('body');
      if (window.PAYWALL_ENABLED) {
        if (typeof window.shopForgetReport === 'function') window.shopForgetReport();
        else window.shopReportId = '';
      }
      const result = window.resolveShopVehicle({ make: read('make'), model: read('model'), year: read('year'), body, engine: '' });
      if (!result.ok) {
        status.textContent = result.error === 'year'
          ? 'Enter a valid four-digit build year.'
          : 'Enter a make and model using letters, numbers and normal punctuation.';
        return;
      }
      status.textContent = matchMessage(result);
      window.dispatchEvent(new CustomEvent('shopthebuild:vehicle-added', { detail: { make: result.make, model: result.model, year: String(result.buildYear), body, matched: result.matched } }));
      panel.open = false;
    });
  });

  if (typeof make !== 'undefined' && make) {
    for (const field of [make,model,year,engine]) {
      field.addEventListener('change', () => {
        window.shopForgetReport?.();
        window.__shopMatch = null;
        selectedMods.clear();
        document.getElementById('results').classList.add('hidden');
      });
    }
    const origMake = make.onchange;
    make.onchange = function () {
      if (!window.__shopApplying) window.__shopMatch = null;
      return origMake.apply(this, arguments);
    };
    const origYear = year.onchange;
    year.onchange = function () {
      if (!window.__shopApplying) window.__shopMatch = null;
      return origYear.apply(this, arguments);
    };
  }
})();
