/* Shared part card markup for the catalogue, listings and admin preview. */
(function () {
  function esc(value) {
    return String(value ?? '').replace(/[&<>"']/g, (ch) => ({
      '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
    }[ch]));
  }

  function money(value) {
    const amount = Number(value);
    if (!Number.isFinite(amount)) return 'Example pricing';
    return new Intl.NumberFormat('en-AU', {
      style: 'currency',
      currency: 'AUD',
      maximumFractionDigits: 0
    }).format(amount);
  }

  function photo(part, base) {
    const raw = String((part && part.photo) || '').trim();
    const root = base || '';
    if (!raw) return root + 'catalog/placeholders/generic.svg';
    if (raw.startsWith('data:image/') || /^https?:\/\//i.test(raw) || raw.startsWith('/')) return raw;
    if (raw.startsWith('../') || raw.startsWith('./')) return raw;
    return root + raw;
  }

  function safeHttp(url) {
    const raw = String(url || '').trim();
    if (!raw) return '';
    try {
      const parsed = new URL(raw);
      if (parsed.protocol === 'http:' || parsed.protocol === 'https:') return parsed.href;
    } catch (error) {
      return '';
    }
    return '';
  }

  function searchHref(name) {
    return 'https://www.ebay.com.au/sch/i.html?_nkw=' + encodeURIComponent(name || 'performance part');
  }

  function card(part, base) {
    const item = part || {};
    const tags = [
      `<span class="tag">${esc(item.category || 'Part')}</span>`,
      item.subcategory ? `<span class="tag support">${esc(item.subcategory)}</span>` : '',
      item.example ? '<span class="tag generic">Example pricing</span>' : ''
    ].join('');
    const affiliate = safeHttp(item.affiliateUrl);
    const buy = safeHttp(item.buyLink);
    const links = affiliate
      ? `<a class="buy-button" href="${esc(affiliate)}" target="_blank" rel="noopener sponsored">Buy</a>`
      : [
        buy ? `<a href="${esc(buy)}" target="_blank" rel="noopener">Search retailer</a>` : '',
        `<a href="${esc(searchHref(item.name))}" target="_blank" rel="noopener">Search listings</a>`
      ].filter(Boolean).join('');
    const placeholder = item.pricingStatus === 'placeholder' || item.example === true || item.generated === true;
    const note = placeholder ? '<p class="placeholder-price-note">Placeholder pricing, not a quote.</p>' : '';
    return `<article class="part-card">
      <div class="part-photo"><img src="${esc(photo(item, base))}" alt="" width="640" height="480" loading="lazy" decoding="async"></div>
      <div class="card-top">${tags}</div>
      <h3>${esc(item.name || 'Untitled part')}</h3>
      <p>${esc(item.description || '')}</p>
      <div class="mod-meta"><div><small>Example price</small><strong>${esc(money(item.price))}</strong></div><div><small>Section</small><strong>${esc(item.section === 'motorbike' ? 'Motorbike' : 'Car')}</strong></div></div>
      ${note}
      <div class="mod-links">${links}</div>
    </article>`;
  }

  window.stbPartCard = { esc, money, photo, card, safeHttp, searchHref };
})();
