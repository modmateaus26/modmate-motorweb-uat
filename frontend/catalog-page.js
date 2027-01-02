/* Public Commodore catalogue. Placeholder rows are not in this file. */
(function () {
  const GROUPS = ['Engine', 'Exhaust', 'Suspension', 'Brakes', 'Interior', 'Exterior'];
  const MODELS = ['VT', 'VX', 'VY', 'VZ', 'VE', 'VF'];
  const root = document.querySelector('[data-catalogue]');
  if (!root) return;
  const mode = root.getAttribute('data-catalogue') || 'full';
  const base = root.getAttribute('data-catalogue-base') || '';
  const state = { group: 'All', model: 'All', query: '' };

  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[ch]));
  }

  function media(part) {
    const graphic = base + (part.graphic || 'catalog/graphics/engine.svg');
    const photo = part.imageKind === 'retailer' && part.photo ? part.photo : graphic;
    return { graphic, photo };
  }

  function teaserCard(part) {
    const { graphic, photo } = media(part);
    const href = base + 'catalog.html#part-' + part.id;
    const buy = part.affiliateUrl
      ? `<a class="buy-button" href="${esc(part.affiliateUrl)}" target="_blank" rel="sponsored noopener nofollow">View at ${esc(part.retailer || 'retailer')}</a>`
      : `<a class="buy-button" href="${esc(href)}">View in catalogue</a>`;
    return `<article class="cat-card cat-card-teaser" id="teaser-${esc(part.id)}" data-group="${esc(part.group)}">
      <img src="${esc(photo)}" data-fallback="${esc(graphic)}" alt="" width="640" height="480" decoding="async">
      <div class="cat-body">
        <p class="cat-kicker">${esc(part.group)} · ${esc(part.brand || part.retailer || '')}</p>
        <h3><a href="${esc(href)}">${esc(part.name)}</a></h3>
        <p class="cat-fitment-line">${esc(part.fitment || 'Confirm the exact car before ordering.')}</p>
        <p class="cat-price"><strong>${esc(part.priceLabel || 'Check price')}</strong></p>
        <p class="cat-note">ShopTheBuild may earn a commission from some links. <a href="${esc(base)}affiliate-disclosure.html">Affiliate disclosure</a></p>
        ${buy}
      </div>
    </article>`;
  }

  function card(part) {
    const graphic = base + (part.graphic || 'catalog/graphics/engine.svg');
    const photo = part.imageKind === 'retailer' && part.photo ? part.photo : graphic;
    const credit = part.imageKind === 'retailer'
      ? `<p class="cat-note">Photo from the ${esc(part.retailer)} product page. If it does not load, the Build Spec graphic is shown instead.</p>`
      : '<p class="cat-note">Build Spec graphic. A licensed product photo has not been added for this part.</p>';
    const allowedFitment = {
      'vt-commodore-cold-air-intake': 1,
      'vz-commodore-cold-air-intake': 1,
      'vt-commodore-exhaust': 1,
      'vy-commodore-brake-upgrade': 1,
      'vz-commodore-lowering-springs': 1,
      've-commodore-coilovers': 1,
      'vf-commodore-coilovers': 1,
      'vf-commodore-exhaust': 1,
      've-commodore-supercharger': 1,
      'vf-commodore-wheels': 1
    };
    const rawFitment = part.fitmentPage;
    const fitmentList = (Array.isArray(rawFitment) ? rawFitment : (rawFitment ? [rawFitment] : []))
      .filter((slug) => allowedFitment[slug]);
    const fitmentLinks = window.STB_FITMENT_PAGES && fitmentList.length
      ? `<p class="cat-fitment-links">${fitmentList.map((slug) => (
        `<a class="cat-fitment-link" href="${esc(base)}fitment/${esc(slug)}">${esc(slug.replace(/-/g, ' '))}</a>`
      )).join(' ')}</p>`
      : '';
    const anchor = 'part-' + part.id;
    const href = base + 'catalog.html#' + anchor;
    const buy = part.affiliateUrl
      ? `<a class="buy-button" href="${esc(part.affiliateUrl)}" target="_blank" rel="sponsored noopener nofollow">View at ${esc(part.retailer || 'retailer')}</a>`
      : '';
    const number = part.partNumber ? ` Part number ${esc(part.partNumber)}.` : '';
    return `<article class="cat-card" id="${esc(anchor)}" data-group="${esc(part.group)}" data-models="${esc((part.models || []).join(' '))}">
      <img src="${esc(photo)}" data-fallback="${esc(graphic)}" alt="" width="640" height="480" loading="lazy" decoding="async">
      <div class="cat-body">
        <p class="cat-kicker">${esc(part.group)} · ${esc(part.brand || part.retailer || '')}</p>
        <h3>${mode === 'teaser' ? `<a href="${esc(href)}">${esc(part.name)}</a>` : esc(part.name)}</h3>
        <p>${esc(part.description || '')}</p>
        <p><strong>Fitment.</strong> ${esc(part.fitment || 'Confirm the exact car before ordering.')}${number}</p>
        <p class="cat-price"><strong>${esc(part.priceLabel || 'Check price')}</strong></p>
        <p class="cat-note">${esc(part.priceNote || '')}</p>
        ${credit}
        <p class="cat-note">ShopTheBuild may earn a commission from some links. <a href="${esc(base)}affiliate-disclosure.html">Affiliate disclosure</a></p>
        ${fitmentLinks}
        ${buy}
      </div>
    </article>`;
  }

  function matches(part) {
    if (state.group !== 'All' && part.group !== state.group) return false;
    if (state.model !== 'All' && !(part.models || []).includes(state.model)) return false;
    if (!state.query) return true;
    const blob = `${part.name} ${part.brand || ''} ${part.partNumber || ''} ${part.fitment || ''} ${part.retailer || ''} ${part.description || ''}`.toLowerCase();
    return blob.includes(state.query);
  }

  function bindImages(scope) {
    scope.querySelectorAll('img[data-fallback]').forEach((img) => {
      const useFallback = () => {
        const fallback = img.getAttribute('data-fallback');
        if (!fallback || img.dataset.fallbackApplied === '1') return;
        img.dataset.fallbackApplied = '1';
        img.src = fallback;
      };
      img.addEventListener('error', useFallback);
      if (img.complete && img.naturalWidth === 0) useFallback();
    });
  }

  function render(parts) {
    const rows = parts.filter(matches);
    if (mode === 'teaser') {
      const picked = [];
      GROUPS.forEach((group) => {
        const hit = parts.find((part) => part.group === group);
        if (hit) picked.push(hit);
      });
      root.innerHTML = `<div class="cat-grid cat-grid-teaser">${picked.slice(0, 3).map(teaserCard).join('')}</div>`;
      bindImages(root);
      return;
    }
    const groups = state.group === 'All' ? GROUPS : [state.group];
    const blocks = groups.map((group) => {
      const items = rows.filter((part) => part.group === group);
      return `<section class="cat-group" id="group-${esc(group.toLowerCase())}">
        <h2>${esc(group)}</h2>
        ${items.length ? `<div class="cat-grid">${items.map(card).join('')}</div>` : '<p class="cat-status">No checked part in this group matches that filter.</p>'}
      </section>`;
    }).join('');
    const status = root.querySelector('[data-role="status"]');
    const board = root.querySelector('[data-role="board"]');
    if (status) status.textContent = `Showing ${rows.length} of ${parts.length} checked Commodore parts.`;
    if (board) {
      board.innerHTML = blocks;
      bindImages(board);
    }
    root.querySelectorAll('[data-group]').forEach((button) => {
      button.classList.toggle('is-active', button.getAttribute('data-group') === state.group);
    });
    root.querySelectorAll('[data-model]').forEach((button) => {
      button.classList.toggle('is-active', button.getAttribute('data-model') === state.model);
    });
    root.querySelectorAll('.cat-jump a').forEach((link) => {
      link.classList.toggle('is-active', link.getAttribute('data-jump') === state.group);
    });
  }

  fetch(base + 'catalog/commodore.json')
    .then((response) => {
      if (!response.ok) throw new Error('Could not load the catalogue');
      return response.json();
    })
    .then((parts) => {
      if (!Array.isArray(parts)) throw new Error('Could not load the catalogue');
      if (mode === 'full') {
        const jump = GROUPS.map((group) => `<a href="#group-${group.toLowerCase()}" data-jump="${esc(group)}">${esc(group)}</a>`).join('');
        const chips = ['All'].concat(GROUPS).map((group) => `<button type="button" data-group="${esc(group)}">${esc(group === 'All' ? 'All groups' : group)}</button>`).join('');
        const models = ['All'].concat(MODELS).map((model) => `<button type="button" data-model="${esc(model)}">${esc(model === 'All' ? 'All series' : model)}</button>`).join('');
        root.innerHTML = `
          <nav class="cat-jump" aria-label="Catalogue groups">${jump}</nav>
          <div class="cat-tools">
            <div>
              <p class="cat-kicker">Group</p>
              <div class="cat-chips" data-role="groups">${chips}</div>
              <p class="cat-kicker">Series</p>
              <div class="cat-chips" data-role="models">${models}</div>
            </div>
            <label>Search<input type="search" data-role="search" placeholder="Name, brand or part number"></label>
          </div>
          <p class="cat-status" data-role="status"></p>
          <div data-role="board"></div>`;
        root.querySelector('[data-role="groups"]').addEventListener('click', (event) => {
          const button = event.target.closest('[data-group]');
          if (!button) return;
          state.group = button.getAttribute('data-group');
          render(parts);
        });
        root.querySelector('[data-role="models"]').addEventListener('click', (event) => {
          const button = event.target.closest('[data-model]');
          if (!button) return;
          state.model = button.getAttribute('data-model');
          render(parts);
        });
        root.querySelector('.cat-jump').addEventListener('click', (event) => {
          const link = event.target.closest('[data-jump]');
          if (!link) return;
          state.group = link.getAttribute('data-jump');
          render(parts);
        });
        const search = root.querySelector('[data-role="search"]');
        search.addEventListener('input', () => {
          state.query = search.value.trim().toLowerCase();
          render(parts);
        });
      }
      render(parts);
      if (location.hash) {
        const id = decodeURIComponent(location.hash.slice(1));
        const target = document.getElementById(id);
        if (target) target.scrollIntoView({ block: 'start' });
      }
    })
    .catch((error) => {
      root.innerHTML = `<p class="cat-status">${esc(error.message)}</p>`;
    });
})();
