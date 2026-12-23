/* Japanese and Ford catalogues.
   Checked rows were read from a retailer page. Example rows are still placeholders. */
(function () {
  const roots = document.querySelectorAll('[data-example-catalogue]');
  if (!roots.length) return;

  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[ch]));
  }

  function card(part, base) {
    const graphic = base + (part.graphic || 'catalog/placeholders/generic.svg');
    const model = (part.models || []).join(', ');
    const hasPhoto = part.imageKind === 'product' && part.photo;
    const src = hasPhoto ? base + part.photo : graphic;
    if (part.example) {
      return `<article class="cat-card" id="part-${esc(part.id)}">
        <img src="${esc(graphic)}" alt="" width="640" height="480" loading="lazy" decoding="async">
        <div class="cat-body">
          <p class="cat-kicker">Example · ${esc(part.group)} · ${esc(model)}</p>
          <h3>${esc(part.name)}</h3>
          <p>${esc(part.description || '')}</p>
          <p><strong>Fitment.</strong> ${esc(part.fitment || 'Example listing only. Not checked fitment.')}</p>
          <p class="cat-price"><strong>${esc(part.priceLabel || 'Example price')}</strong></p>
          <p class="cat-note">${esc(part.priceNote || '')}</p>
          <p class="cat-note">Example graphic. Not a product photo and not a retailer listing.</p>
        </div>
      </article>`;
    }
    const number = part.partNumber ? `<p><strong>Part number.</strong> ${esc(part.partNumber)}</p>` : '';
    const buy = part.affiliateUrl
      ? `<a class="buy-button" href="${esc(part.affiliateUrl)}" target="_blank" rel="noopener">View at ${esc(part.retailer || 'retailer')}</a>`
      : '';
    const photoNote = hasPhoto
      ? `<p class="cat-note">Photo from the ${esc(part.retailer)} product page.</p>`
      : '<p class="cat-note">No product photo is stored for this card. The graphic is a placeholder.</p>';
    return `<article class="cat-card" id="part-${esc(part.id)}">
      <img src="${esc(src)}" data-fallback="${esc(graphic)}" alt="${esc(part.name)}" width="640" height="480" loading="lazy" decoding="async">
      <div class="cat-body">
        <p class="cat-kicker">${esc(part.brand || part.retailer || '')} · ${esc(part.group)} · ${esc(model)}</p>
        <h3>${esc(part.name)}</h3>
        <p>${esc(part.description || '')}</p>
        ${number}
        <p><strong>Fitment.</strong> ${esc(part.fitment || '')}</p>
        <p class="cat-price"><strong>${esc(part.priceLabel || '')}</strong></p>
        <p class="cat-note">${esc(part.priceNote || '')}</p>
        ${photoNote}
        ${buy}
      </div>
    </article>`;
  }

  function bindImages(scope) {
    scope.querySelectorAll('img[data-fallback]').forEach((img) => {
      img.addEventListener('error', () => {
        const fallback = img.getAttribute('data-fallback');
        if (fallback && img.getAttribute('src') !== fallback) img.src = fallback;
      });
    });
  }

  const cache = new Map();

  function load(url) {
    if (!cache.has(url)) {
      cache.set(url, fetch(url).then((response) => {
        if (!response.ok) throw new Error('Could not load the example catalogue');
        return response.json();
      }));
    }
    return cache.get(url);
  }

  roots.forEach((root) => {
    const mode = root.getAttribute('data-example-catalogue') || 'full';
    const base = root.getAttribute('data-example-base') || '';
    const state = { make: '', model: 'All', group: 'All', parts: [], summary: null, checked: [] };

    function mergeChecked(parts, makeName) {
      const real = state.checked.filter((part) => part.make === makeName);
      const covered = new Set();
      real.forEach((part) => {
        (part.models || []).forEach((model) => covered.add(model + '|' + part.group));
      });
      const kept = parts.filter((part) => {
        if (!part.example) return true;
        const model = (part.models || [])[0];
        return !covered.has(model + '|' + part.group);
      });
      return kept.concat(real);
    }

    function makes() {
      return (state.summary && state.summary.makes) || [];
    }

    function currentMake() {
      return makes().find((make) => make.slug === state.make) || makes()[0] || null;
    }

    function focusMake(slug) {
      state.make = slug;
      const make = currentMake();
      state.model = (make && make.models && make.models[0]) || 'All';
      state.group = 'All';
    }

    function applyHash() {
      const hash = (location.hash || '').replace(/^#/, '');
      const match = /^example-([a-z0-9-]+)$/.exec(hash);
      if (!match) return false;
      const found = makes().find((make) => make.slug === match[1]);
      if (!found) return false;
      focusMake(found.slug);
      return true;
    }

    function filtered() {
      return state.parts.filter((part) => {
        if (state.model !== 'All' && !(part.models || []).includes(state.model)) return false;
        if (state.group !== 'All' && part.group !== state.group) return false;
        return true;
      });
    }

    function renderTeaser() {
      const items = makes();
      root.innerHTML = `
        <p class="disclosure-banner">Checked cards use the name, price and fitment read on the retailer page on 17 December 2026. A card marked Example is still a placeholder.</p>
        <div class="cat-chips" role="list">${items.map((make) => (
          `<a href="${esc(base)}catalog.html#example-${esc(make.slug)}">${esc(make.name)}</a>`
        )).join('')}</div>
        <p class="cat-status">${state.checked.length} checked products. Other cards in these categories are still placeholders.</p>`;
    }

    function renderFull() {
      const make = currentMake();
      if (!make) {
        root.innerHTML = '<p class="cat-status">No example catalogue is published.</p>';
        return;
      }
      const makeChips = makes().map((item) => (
        `<button type="button" data-make="${esc(item.slug)}" class="${item.slug === make.slug ? 'is-active' : ''}">${esc(item.name)}</button>`
      )).join('');
      const modelNames = make.models || [];
      const modelChips = ['All'].concat(modelNames).map((name) => (
        `<button type="button" data-model="${esc(name)}" class="${name === state.model ? 'is-active' : ''}">${esc(name === 'All' ? 'All models' : name)}</button>`
      )).join('');
      const groupNames = [];
      state.parts.forEach((part) => {
        if (state.model !== 'All' && !(part.models || []).includes(state.model)) return;
        if (part.group && !groupNames.includes(part.group)) groupNames.push(part.group);
      });
      if (state.group !== 'All' && !groupNames.includes(state.group)) state.group = 'All';
      const rows = filtered();
      const groupChips = ['All'].concat(groupNames).map((name) => (
        `<button type="button" data-group="${esc(name)}" class="${name === state.group ? 'is-active' : ''}">${esc(name === 'All' ? 'All categories' : name)}</button>`
      )).join('');
      const makeLabel = state.model === 'All' ? make.name : `${make.name} ${state.model}`;
      const checkedCount = rows.filter((part) => !part.example).length;
      const placeholderCount = rows.length - checkedCount;
      root.innerHTML = `
        <p class="disclosure-banner">Checked cards use the name, price and fitment read on the retailer page on 17 December 2026. A card marked Example is still a placeholder.</p>
        <div class="cat-tools">
          <div>
            <p class="cat-kicker">Make</p>
            <div class="cat-chips" data-role="makes">${makeChips}</div>
            <p class="cat-kicker">Model</p>
            <div class="cat-chips" data-role="models">${modelChips}</div>
            <p class="cat-kicker">Category</p>
            <div class="cat-chips" data-role="groups">${groupChips}</div>
          </div>
        </div>
        <p class="cat-status">Showing ${rows.length} parts for ${esc(makeLabel)}. ${checkedCount} checked on 17 December 2026. ${placeholderCount} still placeholders.</p>
        <div class="cat-grid">${rows.length ? rows.map((part) => card(part, base)).join('') : '<p class="cat-status">No part matches that filter.</p>'}</div>`;
      bindImages(root);
      root.querySelector('[data-role="makes"]').addEventListener('click', (event) => {
        const button = event.target.closest('[data-make]');
        if (!button) return;
        const slug = button.getAttribute('data-make');
        focusMake(slug);
        if (location.hash !== '#example-' + slug) history.replaceState(null, '', '#example-' + slug);
        showMake();
      });
      root.querySelector('[data-role="models"]').addEventListener('click', (event) => {
        const button = event.target.closest('[data-model]');
        if (!button) return;
        state.model = button.getAttribute('data-model');
        state.group = 'All';
        renderFull();
      });
      root.querySelector('[data-role="groups"]').addEventListener('click', (event) => {
        const button = event.target.closest('[data-group]');
        if (!button) return;
        state.group = button.getAttribute('data-group');
        renderFull();
      });
    }

    function showMake() {
      const make = currentMake();
      if (!make) {
        renderFull();
        return;
      }
      if (mode === 'teaser') {
        renderTeaser();
        return;
      }
      load(base + 'catalog/' + make.file).then((parts) => {
        const rows = Array.isArray(parts) ? parts : [];
        state.parts = mergeChecked(rows, make.name);
        renderFull();
      }).catch((error) => {
        root.innerHTML = `<p class="cat-status">${esc(error.message)}</p>`;
      });
    }

    Promise.all([
      load(base + 'catalog/vehicle-families.json'),
      load(base + 'catalog/checked-vehicle-parts.json')
    ]).then(([summary, checkedDoc]) => {
      state.summary = summary;
      state.checked = Array.isArray(checkedDoc && checkedDoc.parts) ? checkedDoc.parts : [];
      if (!applyHash() && makes()[0]) focusMake(makes()[0].slug);
      showMake();
    }).catch((error) => {
      root.innerHTML = `<p class="cat-status">${esc(error.message)}</p>`;
    });

    window.addEventListener('hashchange', () => {
      if (mode === 'teaser') return;
      const previous = state.make;
      applyHash();
      if (state.make && state.make !== previous) showMake();
    });
  });
})();
