/* Example catalogues for Japanese makes and Ford.
   Every row is a placeholder. Nothing here is checked fitment or a real price. */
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
    const state = { make: '', model: 'All', group: 'All', parts: [], summary: null };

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
      const total = state.summary.partCount || items.reduce((sum, make) => sum + (make.count || 0), 0);
      const models = state.summary.modelCount || items.reduce((sum, make) => sum + ((make.models || []).length), 0);
      root.innerHTML = `
        <p class="disclosure-banner">${esc(state.summary.label || 'Example listing. Not checked fitment. Placeholder price, not a quote.')}</p>
        <div class="cat-chips" role="list">${items.map((make) => (
          `<a href="${esc(base)}catalog.html#example-${esc(make.slug)}">${esc(make.name)} · ${esc(make.count)}</a>`
        )).join('')}</div>
        <p class="cat-status">${esc(total)} example parts across ${esc(models)} models. Each card is a placeholder, not a checked product.</p>`;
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
      root.innerHTML = `
        <p class="disclosure-banner">${esc(state.summary.label || '')}</p>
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
        <p class="cat-status">Showing ${rows.length} example ${rows.length === 1 ? 'part' : 'parts'} for ${esc(makeLabel)}. Placeholder prices, not checked fitment.</p>
        <div class="cat-grid">${rows.length ? rows.map((part) => card(part, base)).join('') : '<p class="cat-status">No example part matches that filter.</p>'}</div>`;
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
        state.parts = Array.isArray(parts) ? parts : [];
        renderFull();
      }).catch((error) => {
        root.innerHTML = `<p class="cat-status">${esc(error.message)}</p>`;
      });
    }

    load(base + 'catalog/vehicle-families.json').then((summary) => {
      state.summary = summary;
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
