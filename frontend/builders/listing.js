/* Listing page for a builder or retailer JSON file. Contact fields stay blank until supplied. */
(function () {
  const root = document.getElementById('listing');
  const cards = window.stbPartCard;
  if (!root || !cards) return;
  const base = '../';

  function blank(value) {
    const text = String(value || '').trim();
    return text || 'Details coming soon';
  }

  function website(value) {
    const href = cards.safeHttp(value);
    if (!href) return 'Details coming soon';
    return `<a href="${cards.esc(href)}" target="_blank" rel="noopener">${cards.esc(href.replace(/^https?:\/\//, ''))}</a>`;
  }

  fetch(root.getAttribute('data-src'))
    .then((response) => {
      if (!response.ok) throw new Error('Could not load this listing');
      return response.json();
    })
    .then((doc) => {
      const parts = Array.isArray(doc.parts) ? doc.parts.slice() : [];
      const state = { category: 'All', sort: 'price-asc' };
      const categories = [...new Set(parts.map((part) => part.category).filter(Boolean))];

      root.innerHTML = `
        <p class="eyebrow">${cards.esc(doc.kindLabel || 'Listing')}</p>
        <h1>${cards.esc(doc.name || 'Listing')}</h1>
        <p class="example-banner">${cards.esc(doc.banner || 'Example listing')}</p>
        <dl class="listing-facts">
          <div><dt>Location</dt><dd>${cards.esc(blank(doc.location))}</dd></div>
          <div><dt>Phone</dt><dd>${cards.esc(blank(doc.phone))}</dd></div>
          <div><dt>Email</dt><dd>${cards.esc(blank(doc.email))}</dd></div>
          <div><dt>Website</dt><dd>${website(doc.website)}</dd></div>
        </dl>
        <h2>About</h2>
        <p class="parts-lead">${cards.esc(blank(doc.about))}</p>
        <div class="catalog-toolbar">
          <div class="stage-tabs" data-role="filters" role="tablist" aria-label="Item categories"></div>
          <label class="catalog-search">Sort by price
            <select data-role="sort">
              <option value="price-asc">Low to high</option>
              <option value="price-desc">High to low</option>
              <option value="catalog">Listed order</option>
            </select>
          </label>
        </div>
        <p class="catalog-status" data-role="status"></p>
        <div class="parts-grid" data-role="grid"></div>`;

      const filters = root.querySelector('[data-role="filters"]');
      const sort = root.querySelector('[data-role="sort"]');
      const grid = root.querySelector('[data-role="grid"]');
      const status = root.querySelector('[data-role="status"]');

      function render() {
        filters.innerHTML = ['All'].concat(categories).map((name) => (
          `<button type="button" class="${name === state.category ? 'active' : ''}" data-category="${cards.esc(name)}">${cards.esc(name)}</button>`
        )).join('');
        filters.querySelectorAll('button').forEach((button) => {
          button.addEventListener('click', () => {
            state.category = button.getAttribute('data-category');
            render();
          });
        });
        let rows = parts.filter((part) => state.category === 'All' || part.category === state.category);
        if (state.sort === 'price-asc') rows = rows.slice().sort((a, b) => Number(a.price) - Number(b.price));
        else if (state.sort === 'price-desc') rows = rows.slice().sort((a, b) => Number(b.price) - Number(a.price));
        grid.innerHTML = rows.map((part) => cards.card(part, base)).join('') || '<p class="catalog-empty">No items in that category.</p>';
        const priced = rows.filter((part) => part.example !== true).length;
        status.textContent = priced
          ? `${rows.length} item${rows.length === 1 ? '' : 's'}. ${doc.pricingNote || 'Confirm the price on the retailer page.'}`
          : `${rows.length} item${rows.length === 1 ? '' : 's'}.`;
      }

      sort.addEventListener('change', () => {
        state.sort = sort.value;
        render();
      });
      render();
    })
    .catch((error) => {
      root.innerHTML = `<p class="catalog-status">${cards.esc(error.message)}</p>`;
    });
})();
