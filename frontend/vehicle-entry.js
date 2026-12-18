(() => {
  'use strict';
  const YEAR_PAD = 25;
  const reserved = new Set(['__proto__', 'prototype', 'constructor']);
  const textOK = s => s.length > 0 && /^[\p{L}\p{N} .,'’()\/+_–—-]+$/u.test(s) && !reserved.has(s.toLowerCase());

  function loose(s) {
    return String(s || '').toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim().replace(/\s+/g, ' ');
  }
  function tokens(s) {
    return String(s || '').toLowerCase().match(/[a-z]+|\d+(?:\.\d+)?/g) || [];
  }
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
  function widened(span) {
    return { start: span.start - YEAR_PAD, end: span.end + YEAR_PAD };
  }
  function originalDistance(year, span) {
    if (year >= span.start && year <= span.end) return 0;
    return year < span.start ? span.start - year : year - span.end;
  }
  function nameRank(query, model) {
    const q = loose(query);
    const m = loose(model);
    if (!q || !m) return 9;
    if (m === q) return 0;
    if (m.startsWith(q + ' ') || m.startsWith(q) && (m.length === q.length || m[q.length] === ' ')) return 1;
    if (m.endsWith(' ' + q) || m.includes(' ' + q + ' ')) return 2;
    const qc = q.replace(/ /g, '');
    const mc = m.replace(/ /g, '');
    if (qc && mc.startsWith(qc) && (mc.length === qc.length || !/[a-z0-9]/.test(m[q.length] || ' '))) return 1;
    return 9;
  }
  function engineScore(engineText, candidate) {
    const wanted = tokens(engineText);
    if (!wanted.length) return 0;
    const hay = new Set(tokens(`${candidate.engine} ${candidate.model} ${candidate.yearKey}`));
    let score = 0;
    for (const token of wanted) if (hay.has(token)) score += token.length >= 2 ? 2 : 1;
    return score;
  }
  function catalogueMatches(mk, mo, yearNum, engineText) {
    const makeKey = Object.keys(vehicles).find(k => k.toLowerCase() === String(mk).trim().toLowerCase());
    if (!makeKey) return [];
    const hits = [];
    for (const modelName of Object.keys(vehicles[makeKey])) {
      const rank = nameRank(mo, modelName);
      if (rank === 9) continue;
      const years = vehicles[makeKey][modelName];
      for (const yearKey of Object.keys(years)) {
        const span = parseSpan(yearKey);
        if (!span) continue;
        const wide = widened(span);
        if (yearNum < wide.start || yearNum > wide.end) continue;
        const rec = years[yearKey];
        if (!rec) continue;
        hits.push({
          make: makeKey,
          model: modelName,
          yearKey,
          engine: rec[0],
          identityOnly: !!(rec[2] && rec[2].identityOnly),
          rank,
          distance: originalDistance(yearNum, span),
          span
        });
      }
    }
    const usable = hits;
    usable.forEach(h => { h.engineScore = engineScore(engineText, h); });
    const bestEngine = usable.reduce((n, h) => Math.max(n, h.engineScore), 0);
    const pool = (String(engineText || '').trim() && bestEngine > 0) ? usable.filter(h => h.engineScore === bestEngine) : usable;
    pool.sort((a, b) => a.distance - b.distance || b.engineScore - a.engineScore || a.rank - b.rank || a.model.localeCompare(b.model) || a.yearKey.localeCompare(b.yearKey));
    return pool;
  }

  function applyMatch(chosen, alternatives, buildYear, body, engineText) {
    const outside = buildYear < chosen.span.start || buildYear > chosen.span.end;
    window.__shopApplying = true;
    window.__shopMatch = {
      buildYear,
      range: chosen.yearKey,
      outside,
      make: chosen.make,
      model: chosen.model,
      engine: chosen.engine,
      body: String(body || ''),
      engineFamily: /\bea888\b/i.test(engineText || '') && /\bgen\s*3\b/i.test(engineText || '') && /\bis38\b/i.test(engineText || '') ? 'EA888 Gen 3 IS38' : ''
    };
    const addOption = (el, value) => { if (![...el.options].some(o => o.value === value)) el.add(new Option(value, value)); };
    addOption(make, chosen.make);
    make.value = chosen.make;
    make.onchange();
    model.value = chosen.model;
    model.onchange();
    year.value = chosen.yearKey;
    year.onchange();
    engine.innerHTML = '';
    alternatives.forEach((alt, i) => {
      alt.token = String(i);
      const label = alt.model === chosen.model && alt.yearKey === chosen.yearKey
        ? alt.engine
        : `${alt.engine} · ${alt.model} · ${alt.yearKey}`;
      engine.add(new Option(label, alt.token));
    });
    engine.value = String(Math.max(0, alternatives.indexOf(chosen)));
    engine.disabled = false;
    engine.onchange = () => {
      const next = alternatives[Number(engine.value)];
      if (next) applyMatch(next, alternatives, buildYear, body, engineText);
    };
    window.__shopApplying = false;
    selectedMods.clear();
    runVehicle();
    return { matched: true, outside, buildYear, ...chosen };
  }

  function identityFallback(mk, mo, yr, body) {
    const typedMake = mk;
    mk = Object.keys(vehicles).find(k => k.toLowerCase() === mk.toLowerCase()) || mk;
    if (!Object.hasOwn(vehicles, mk)) vehicles[mk] = Object.create(null);
    mo = Object.keys(vehicles[mk]).find(k => k.toLowerCase() === mo.toLowerCase()) || mo;
    if (!Object.hasOwn(vehicles[mk], mo)) vehicles[mk][mo] = Object.create(null);
    const key = String(yr);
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
    if (result.outside) return `Your ${result.buildYear} is matched to factory years ${result.yearKey} ${result.make} ${result.model} (${result.engine}). Confirm exact year, trim and part number before ordering.`;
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
    const matches = catalogueMatches(mk, mo, +yr, engineText);
    if (matches.length) return { ok: true, ...applyMatch(matches[0], matches, +yr, body, engineText) };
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
      window.dispatchEvent(new CustomEvent('modmate:vehicle-added', { detail: { make: result.make, model: result.model, year: String(result.buildYear), body, matched: result.matched } }));
      panel.open = false;
    });
  });

  if (typeof make !== 'undefined' && make) {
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
