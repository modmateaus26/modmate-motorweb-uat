/* Motorbike builders directory and the in-browser build planner. No network calls except the local directory file. */
(function motorbikeDirectory() {
  const root = document.getElementById('motorbikeDirectory');
  const cards = window.stbPartCard;

  function ready() {
    window.__stbDirectoryReady = true;
    window.dispatchEvent(new CustomEvent('stb-motorbike-directory-ready'));
  }

  function esc(value) {
    if (cards && cards.esc) return cards.esc(value);
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[ch]));
  }

  if (!root) {
    ready();
    return;
  }

  const states = ['All', 'NSW', 'VIC', 'QLD', 'WA', 'SA', 'TAS'];
  const state = { query: '', region: 'All', builders: [] };

  function website(value) {
    const href = cards && cards.safeHttp ? cards.safeHttp(value) : '';
    if (!href) return '';
    const label = href.replace(/^https?:\/\//, '');
    return `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(label)}</a>`;
  }

  function phoneLink(value) {
    const text = String(value || '').trim();
    if (!text) return '';
    const dial = text.replace(/[^\d+]/g, '');
    if (!dial) return esc(text);
    return `<a href="tel:${esc(dial)}">${esc(text)}</a>`;
  }

  function emailLink(value) {
    const text = String(value || '').trim();
    if (!text) return '';
    return `<a href="mailto:${esc(text)}">${esc(text)}</a>`;
  }

  function social(label, value) {
    const href = cards && cards.safeHttp ? cards.safeHttp(value) : '';
    if (!href) return '';
    return `<a href="${esc(href)}" target="_blank" rel="noopener">${esc(label)}</a>`;
  }

  function logo(builder) {
    const src = String(builder.logo || '').trim();
    // Only same-site relative image paths are rendered.
    if (!src || /^(?:[a-z]+:|\/\/)/i.test(src) || src.includes('..')) return '';
    return `<img class="builder-logo" src="${esc(src)}" alt="${esc(builder.name || 'Builder')} logo" width="96" height="96" loading="lazy" decoding="async">`;
  }

  function matches(builder) {
    if (state.region !== 'All' && builder.state !== state.region) return false;
    const query = state.query.trim().toLowerCase();
    if (!query) return true;
    const blob = [
      builder.name, builder.location, builder.suburb, builder.state, builder.address,
      builder.specialty, builder.phone, builder.email, builder.owner, builder.abn, builder.alsoRegistered
    ].join(' ').toLowerCase();
    return blob.includes(query);
  }

  root.innerHTML = `
    <div class="builder-toolbar">
      <div class="stage-tabs" role="group" aria-label="Filter by state">${states.map((name) => `<button type="button" data-state="${esc(name)}">${esc(name)}</button>`).join('')}</div>
      <label class="catalog-search">Search builders
        <input type="search" data-role="search" placeholder="Name, suburb or specialty">
      </label>
    </div>
    <p class="catalog-status" data-role="status" role="status"></p>
    <div data-role="list"></div>`;
  const statusEl = root.querySelector('[data-role="status"]');
  const listEl = root.querySelector('[data-role="list"]');
  statusEl.textContent = 'Loading builders…';

  function render() {
    const rows = state.builders.filter(matches);
    root.querySelectorAll('[data-state]').forEach((button) => {
      const on = button.getAttribute('data-state') === state.region;
      button.classList.toggle('active', on);
      button.setAttribute('aria-pressed', on ? 'true' : 'false');
    });
    statusEl.textContent = `Showing ${rows.length} of ${state.builders.length} builders.`;
    if (!rows.length) {
      listEl.innerHTML = '<p class="catalog-empty">No builders match that search. Try another state, or <a href="workshops.html#list-workshop">claim a free listing</a>.</p>';
      return;
    }
    listEl.innerHTML = `<ul class="builder-results">${rows.map((builder) => {
      const facts = [
        phoneLink(builder.phone),
        emailLink(builder.email),
        website(builder.website),
        social('Facebook', builder.facebook),
        social('Instagram', builder.instagram)
      ].filter(Boolean);
      const pending = builder.status === 'pending'
        ? '<p class="builder-pending">Pending — not yet approved or claimed</p>'
        : '';
      const ownerBits = [
        builder.owner,
        builder.abn ? 'ABN ' + builder.abn : '',
        builder.alsoRegistered ? 'Also registered ' + builder.alsoRegistered : ''
      ].filter(Boolean);
      const address = String(builder.address || '').trim();
      return `<li class="directory-card builder-card${pending ? ' is-pending' : ''}">
        ${pending}
        ${logo(builder)}
        <h3>${esc(builder.name)}</h3>
        <p class="directory-meta">${esc(builder.location || [builder.suburb, builder.state].filter(Boolean).join(', '))}</p>
        ${address ? `<p>${esc(address)}</p>` : ''}
        <p>${esc(builder.specialty || '')}</p>
        ${ownerBits.length ? `<p class="builder-owner">${esc(ownerBits.join(' · '))}</p>` : ''}
        ${facts.length ? `<div class="builder-facts">${facts.join('')}</div>` : ''}
      </li>`;
    }).join('')}</ul>`;
  }

  root.querySelectorAll('[data-state]').forEach((button) => {
    button.addEventListener('click', () => {
      state.region = button.getAttribute('data-state');
      render();
    });
  });
  root.querySelector('[data-role="search"]').addEventListener('input', (event) => {
    state.query = event.target.value;
    render();
  });

  fetch('motorbike-builders.json', { cache: 'no-store' })
    .then((response) => {
      if (!response.ok) throw new Error('Could not load the builders directory');
      return response.json();
    })
    .then((doc) => {
      state.builders = Array.isArray(doc.builders) ? doc.builders : [];
      render();
    })
    .catch((error) => {
      root.innerHTML = `<p class="catalog-status">${esc(error.message)}</p>`;
    })
    .then(ready);
})();

(function motorbikePlanner() {
  const root = document.getElementById('bikePlanner');
  if (!root) return;
  const KEY = 'stb-motorbike-planner';
  const styles = [
    {
      id: 'chopper',
      name: 'Custom chopper',
      parts: [
        { id: 'tyres', stage: 'Stage 1', name: 'Tyres and tubes', price: 420 },
        { id: 'brakes', stage: 'Stage 1', name: 'Brake lines and pads', price: 680 },
        { id: 'forks', stage: 'Stage 1', name: 'Fork service', price: 540 },
        { id: 'exhaust', stage: 'Stage 2', name: 'Exhaust system', price: 890 },
        { id: 'air', stage: 'Stage 2', name: 'Air cleaner', price: 260 },
        { id: 'tune', stage: 'Stage 2', name: 'Ignition and tune', price: 720 },
        { id: 'bars', stage: 'Stage 3', name: 'Bars and controls', price: 640 },
        { id: 'seat', stage: 'Stage 3', name: 'Seat', price: 480 },
        { id: 'paint', stage: 'Stage 3', name: 'Paint and finish', price: 1800 }
      ]
    },
    {
      id: 'cafe',
      name: 'Café racer',
      parts: [
        { id: 'tyres', stage: 'Stage 1', name: 'Road tyres', price: 380 },
        { id: 'brakes', stage: 'Stage 1', name: 'Brake upgrade', price: 620 },
        { id: 'suspension', stage: 'Stage 1', name: 'Suspension refresh', price: 760 },
        { id: 'exhaust', stage: 'Stage 2', name: 'Exhaust system', price: 740 },
        { id: 'tune', stage: 'Stage 2', name: 'Fuelling or tune', price: 560 },
        { id: 'controls', stage: 'Stage 2', name: 'Rearset controls', price: 490 },
        { id: 'seat', stage: 'Stage 3', name: 'Seat and cowl', price: 420 },
        { id: 'bars', stage: 'Stage 3', name: 'Clip-on bars', price: 310 },
        { id: 'lights', stage: 'Stage 3', name: 'Lights and wiring check', price: 280 }
      ]
    },
    {
      id: 'scrambler',
      name: 'Scrambler',
      parts: [
        { id: 'tyres', stage: 'Stage 1', name: 'Dual-purpose tyres', price: 410 },
        { id: 'brakes', stage: 'Stage 1', name: 'Brake pads', price: 240 },
        { id: 'suspension', stage: 'Stage 1', name: 'Suspension', price: 820 },
        { id: 'exhaust', stage: 'Stage 2', name: 'Exhaust system', price: 690 },
        { id: 'tune', stage: 'Stage 2', name: 'Airbox and tune', price: 520 },
        { id: 'guards', stage: 'Stage 2', name: 'Engine guards', price: 360 },
        { id: 'seat', stage: 'Stage 3', name: 'Seat', price: 340 },
        { id: 'bars', stage: 'Stage 3', name: 'High bars and controls', price: 450 },
        { id: 'bash', stage: 'Stage 3', name: 'Bash protection', price: 290 }
      ]
    },
    {
      id: 'street',
      name: 'Performance street bike',
      parts: [
        { id: 'tyres', stage: 'Stage 1', name: 'Tyres', price: 460 },
        { id: 'brakes', stage: 'Stage 1', name: 'Brake pads and fluid', price: 320 },
        { id: 'chain', stage: 'Stage 1', name: 'Chain and sprockets', price: 280 },
        { id: 'exhaust', stage: 'Stage 2', name: 'Slip-on exhaust', price: 640 },
        { id: 'tune', stage: 'Stage 2', name: 'ECU flash', price: 590 },
        { id: 'shifter', stage: 'Stage 2', name: 'Quickshifter', price: 420 },
        { id: 'suspension', stage: 'Stage 3', name: 'Suspension', price: 1100 },
        { id: 'levers', stage: 'Stage 3', name: 'Levers and controls', price: 220 },
        { id: 'body', stage: 'Stage 3', name: 'Fairing and fastener check', price: 180 }
      ]
    },
    {
      id: 'harley',
      name: 'Harley custom',
      parts: [
        { id: 'tyres', stage: 'Stage 1', name: 'Tyres', price: 520 },
        { id: 'brakes', stage: 'Stage 1', name: 'Brakes', price: 740 },
        { id: 'service', stage: 'Stage 1', name: 'Service and fluids', price: 380 },
        { id: 'exhaust', stage: 'Stage 2', name: 'Exhaust system', price: 980 },
        { id: 'air', stage: 'Stage 2', name: 'Air cleaner', price: 340 },
        { id: 'tune', stage: 'Stage 2', name: 'Dyno tune', price: 650 },
        { id: 'bars', stage: 'Stage 3', name: 'Bars and risers', price: 560 },
        { id: 'seat', stage: 'Stage 3', name: 'Seat', price: 470 },
        { id: 'wheels', stage: 'Stage 3', name: 'Wheel and tyre package', price: 1600 }
      ]
    }
  ];
  const byId = Object.fromEntries(styles.map((style) => [style.id, style]));
  const money = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 });
  const selected = new Set();
  let styleId = styles[0].id;
  let message = '';

  function readSave() {
    try {
      const saved = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (!saved || !byId[saved.style] || !Array.isArray(saved.parts)) return null;
      return saved;
    } catch (error) {
      return null;
    }
  }

  function applySave(saved) {
    styleId = saved.style;
    selected.clear();
    const known = new Set(byId[styleId].parts.map((part) => part.id));
    saved.parts.forEach((id) => { if (known.has(id)) selected.add(id); });
  }

  const existing = readSave();
  if (existing) {
    applySave(existing);
    message = 'Saved build loaded from this browser.';
  }

  function total() {
    return byId[styleId].parts.reduce((sum, part) => sum + (selected.has(part.id) ? part.price : 0), 0);
  }

  function render() {
    const style = byId[styleId];
    const styleButtons = styles.map((item) => (
      `<button type="button" class="${item.id === styleId ? 'active' : ''}" data-style="${item.id}" aria-pressed="${item.id === styleId ? 'true' : 'false'}">${item.name}</button>`
    )).join('');
    let lastStage = '';
    const parts = style.parts.map((part) => {
      const heading = part.stage !== lastStage ? `<p class="bike-stage">${part.stage}</p>` : '';
      lastStage = part.stage;
      return `${heading}<label class="bike-part"><input type="checkbox" value="${part.id}" ${selected.has(part.id) ? 'checked' : ''}><span><small>${part.stage.toUpperCase()}</small>${part.name}</span><strong>${money.format(part.price)}</strong></label>`;
    }).join('');
    root.innerHTML = `
      <div class="bike-style-tabs" role="group" aria-label="Bike style">${styleButtons}</div>
      <div>${parts}</div>
      <div class="bike-total">
        <div><small>Planning total</small><strong>${money.format(total())}</strong></div>
        <div class="bike-actions">
          <button type="button" data-action="save">Save build</button>
          <button type="button" class="outline" data-action="clear">Clear saved build</button>
        </div>
      </div>
      <p class="bike-saved" role="status">${message}</p>
      <p class="placeholder-price-note">Planning ranges only, not a quote from a builder.</p>`;
    root.querySelectorAll('[data-style]').forEach((button) => {
      button.addEventListener('click', () => {
        styleId = button.getAttribute('data-style');
        selected.clear();
        message = '';
        render();
      });
    });
    root.querySelectorAll('input[type="checkbox"]').forEach((box) => {
      box.addEventListener('change', () => {
        if (box.checked) selected.add(box.value);
        else selected.delete(box.value);
        message = '';
        render();
      });
    });
    root.querySelector('[data-action="save"]').addEventListener('click', () => {
      try {
        localStorage.setItem(KEY, JSON.stringify({ style: styleId, parts: [...selected], savedAt: new Date().toISOString() }));
        message = 'Build saved in this browser.';
      } catch (error) {
        message = 'This browser could not save the build.';
      }
      render();
    });
    root.querySelector('[data-action="clear"]').addEventListener('click', () => {
      try { localStorage.removeItem(KEY); } catch (error) {}
      selected.clear();
      message = 'Saved build cleared from this browser.';
      render();
    });
  }

  render();
})();
