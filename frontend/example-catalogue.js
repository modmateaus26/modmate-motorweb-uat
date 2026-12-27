/* Japanese and Ford catalogues.
   Only checked retailer products are shown on the public pages. */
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
    const number = part.partNumber ? `<p><strong>Part number.</strong> ${esc(part.partNumber)}</p>` : '';
    const buy = part.affiliateUrl
      ? `<a class="buy-button" href="${esc(part.affiliateUrl)}" target="_blank" rel="noopener">View at ${esc(part.retailer || 'retailer')}</a>`
      : '';
    const photoNote = hasPhoto
      ? `<p class="cat-note">Photo from the ${esc(part.retailer)} product page.</p>`
      : '<p class="cat-note">No product photo is stored for this card. A category graphic is shown instead.</p>';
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
        if (!response.ok) throw new Error('Could not load the catalogue');
        return response.json();
      }));
    }
    return cache.get(url);
  }

  roots.forEach((root) => {
    const mode = root.getAttribute('data-example-catalogue') || 'full';
    const base = root.getAttribute('data-example-base') || '';
    const state = { make: '', model: 'All', group: 'All', parts: [], summary: null, checked: [] };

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

    function checkedForMake(makeName) {
      return state.checked.filter((part) => part.make === makeName && part.example !== true);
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
        <p class="disclosure-banner">Checked cards use the name, price and fitment read on the retailer page on the date in each price note.</p>
        <div class="cat-chips" role="list">${items.map((make) => (
          `<a href="${esc(base)}catalog.html#example-${esc(make.slug)}">${esc(make.name)}</a>`
        )).join('')}</div>
        <p class="cat-status">${state.checked.length} checked products for Toyota, Nissan, Mazda, Subaru, Mitsubishi, Honda, Ford, Holden, Hyundai, Volkswagen, Isuzu and Kia.</p>`;
    }

    function renderFull() {
      const make = currentMake();
      if (!make) {
        root.innerHTML = '<p class="cat-status">No checked catalogue is published for these makes yet.</p>';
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
      root.innerHTML = `
        <p class="disclosure-banner">Checked cards use the name, price and fitment read on the retailer page on the date in each price note.</p>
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
        <p class="cat-status">${rows.length ? `Showing ${rows.length} checked part${rows.length === 1 ? '' : 's'} for ${esc(makeLabel)}.` : `No checked parts are listed for ${esc(makeLabel)} yet.`}</p>
        <div class="cat-grid">${rows.length ? rows.map((part) => card(part, base)).join('') : '<p class="cat-status">Choose another make or model, or open the checked Commodore list above.</p>'}</div>`;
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
      state.parts = checkedForMake(make.name);
      renderFull();
    }

    Promise.all([
      load(base + 'catalog/vehicle-families.json'),
      load(base + 'catalog/checked-vehicle-parts.json')
    ]).then(([summary, checkedDoc]) => {
      state.summary = summary;
      state.checked = Array.isArray(checkedDoc && checkedDoc.parts) ? checkedDoc.parts.filter((part) => part.example !== true) : [];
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
