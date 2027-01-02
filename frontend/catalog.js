/* Public catalogue: search, category, subcategory, section and 24-per-page paging. */
(function () {
  const dataApi = window.stbCatalogData;
  const cards = window.stbPartCard;
  if (!dataApi || !cards) return;

  const HASH_FILTERS = {
    chopper: { section: 'motorbike', category: 'Chopper' },
    'harley-davidson': { section: 'motorbike', category: 'Harley-Davidson' },
    'motorbike-performance': { section: 'motorbike', category: 'Performance', subcategory: 'Motorbike performance' },
    holley: { section: 'car', category: 'Holley' },
    'car-parts': { section: 'car', category: 'Car parts' },
    'car-performance': { section: 'car', category: 'Performance' }
  };

  const mounts = [];

  function hashId() {
    const live = (location.hash || '').replace(/^#/, '');
    const raw = live || window.__stbPendingHash || '';
    if (!raw) return '';
    try { return decodeURIComponent(raw); }
    catch (error) { return raw; }
  }

  function perfCategory(index) {
    return (index.categories || []).find((category) => category.name === 'Performance') || null;
  }

  function categoriesFor(index, section) {
    return (index.categories || []).filter((category) => category.section === section || category.name === 'Performance');
  }

  function subcategoriesFor(index, section) {
    const performance = perfCategory(index);
    if (!performance) return [];
    return (performance.subcategories || []).filter((sub) => sub.section === section || sub.section === 'mixed');
  }

  function mount(root) {
    const section = root.getAttribute('data-catalog-section');
    const base = root.getAttribute('data-catalog-base') || '';
    const state = {
      section,
      base,
      index: null,
      parts: [],
      loaded: new Set(),
      inflight: new Map(),
      category: 'All',
      subcategory: 'All',
      query: '',
      page: 1,
      loadingNote: 'Loading catalogue…',
      seedMarked: false
    };
    const els = {
      filters: root.querySelector('[data-role="filters"]'),
      subfilters: root.querySelector('[data-role="subfilters"]'),
      search: root.querySelector('[data-role="search"]'),
      status: root.querySelector('[data-role="status"]'),
      grid: root.querySelector('[data-role="grid"]'),
      pager: root.querySelector('[data-role="pager"]')
    };
    mounts.push({ section, state, els, root });

    function filesForSmall() {
      return categoriesFor(state.index, section).map((category) => category.file).filter(Boolean);
    }

    function filesForPerformance(subName) {
      return subcategoriesFor(state.index, section)
        .filter((sub) => subName === 'All' || sub.name === subName)
        .map((sub) => sub.file);
    }

    async function loadFiles(files) {
      const pending = files.filter((file) => file && !state.loaded.has(file));
      if (!pending.length) return;
      await Promise.all(pending.map(async (file) => {
        if (!state.inflight.has(file)) state.inflight.set(file, dataApi.loadParts(base, file));
        const parts = await state.inflight.get(file);
        if (state.loaded.has(file)) return;
        state.loaded.add(file);
        state.parts.push(...parts);
      }));
    }

    function isPublic(part) {
      if (!part || part.public === false) return false;
      if (part.example === true || part.generated === true || part.pricingStatus === 'placeholder') return false;
      return true;
    }

    function filtered() {
      const query = state.query.trim().toLowerCase();
      return state.parts.filter((part) => {
        if (!isPublic(part)) return false;
        if (part.section !== section) return false;
        if (state.category !== 'All' && part.category !== state.category) return false;
        if (state.subcategory !== 'All' && (part.subcategory || '') !== state.subcategory) return false;
        if (!query) return true;
        const blob = `${part.name} ${part.description || ''} ${part.category} ${part.subcategory || ''}`.toLowerCase();
        return blob.includes(query);
      });
    }

    function renderFilters() {
      const categories = categoriesFor(state.index, section);
      const buttons = [{ name: 'All', hash: section === 'motorbike' ? 'motorbike' : 'car-catalogue' }]
        .concat(categories.map((category) => ({
          name: category.name,
          hash: category.name === 'Chopper' ? 'chopper'
            : category.name === 'Harley-Davidson' ? 'harley-davidson'
            : category.name === 'Holley' ? 'holley'
            : category.name === 'Car parts' ? 'car-parts'
            : section === 'motorbike' ? 'motorbike-performance' : 'car-performance'
        })));
      els.filters.innerHTML = buttons.map((button) => (
        `<button type="button" class="${button.name === state.category ? 'active' : ''}" data-category="${cards.esc(button.name)}" data-hash="${cards.esc(button.hash)}">${cards.esc(button.name)}</button>`
      )).join('');
      els.filters.querySelectorAll('button').forEach((button) => {
        button.addEventListener('click', () => {
          state.category = button.getAttribute('data-category');
          state.page = 1;
          state.loadAllPerformance = false;
          if (state.category === 'Performance') {
            const first = subcategoriesFor(state.index, section)[0];
            state.subcategory = first ? first.name : 'All';
          } else if (state.category !== 'All') {
            state.subcategory = 'All';
          }
          const nextHash = button.getAttribute('data-hash');
          if (nextHash && location.hash !== '#' + nextHash) location.hash = nextHash;
          render();
          ensureNeeded();
        });
      });

      const showSubs = state.category === 'All' || state.category === 'Performance';
      const subs = subcategoriesFor(state.index, section);
      els.subfilters.hidden = !showSubs || !subs.length;
      els.subfilters.innerHTML = showSubs ? ['All'].concat(subs.map((sub) => sub.name)).map((name) => (
        `<button type="button" class="${name === state.subcategory ? 'active' : ''}" data-sub="${cards.esc(name)}">${cards.esc(name === 'All' ? 'All areas' : name)}</button>`
      )).join('') : '';
      els.subfilters.querySelectorAll('button').forEach((button) => {
        button.addEventListener('click', () => {
          state.subcategory = button.getAttribute('data-sub');
          state.loadAllPerformance = state.subcategory === 'All';
          state.page = 1;
          render();
          ensureNeeded();
        });
      });
    }

    function render() {
      if (!state.index) return;
      renderFilters();
      const rows = filtered();
      const pageSize = state.index.pageSize || dataApi.PAGE_SIZE;
      const pages = Math.max(1, Math.ceil(rows.length / pageSize));
      if (state.page > pages) state.page = pages;
      const start = (state.page - 1) * pageSize;
      const slice = rows.slice(start, start + pageSize);
      els.grid.innerHTML = slice.length
        ? slice.map((part) => cards.card(part, state.base)).join('')
        : '<p class="catalog-empty">No checked parts match that search.</p>';
      const from = rows.length ? start + 1 : 0;
      const to = Math.min(start + pageSize, rows.length);
      const loading = state.loadingNote ? ` ${state.loadingNote}` : '';
      const hint = (state.category === 'All' || state.category === 'Performance') && state.subcategory === 'All' && !state.loadAllPerformance && !state.query.trim()
        ? ' Choose a performance area, or search, to include the larger performance list.'
        : '';
      els.status.textContent = rows.length
        ? `Showing ${from}–${to} of ${rows.length}.${loading}${hint}`
        : `No checked parts are published in this list yet.${loading}`;
      const pageButtons = [];
      const windowStart = Math.max(1, state.page - 2);
      const windowEnd = Math.min(pages, windowStart + 4);
      for (let page = windowStart; page <= windowEnd; page += 1) {
        pageButtons.push(`<button type="button" class="${page === state.page ? 'active' : ''}" data-page="${page}">${page}</button>`);
      }
      els.pager.innerHTML = `
        <button type="button" data-page="prev" ${state.page === 1 ? 'disabled' : ''}>Previous</button>
        ${pageButtons.join('')}
        <button type="button" data-page="next" ${state.page === pages ? 'disabled' : ''}>Next</button>
        <span>Page ${state.page} of ${pages}</span>`;
      els.pager.querySelectorAll('button').forEach((button) => {
        button.addEventListener('click', () => {
          const value = button.getAttribute('data-page');
          if (value === 'prev') state.page = Math.max(1, state.page - 1);
          else if (value === 'next') state.page = Math.min(pages, state.page + 1);
          else state.page = Number(value);
          render();
          root.scrollIntoView({ block: 'start' });
        });
      });
    }

    function neededFiles() {
      const small = filesForSmall();
      const browsingPerformance = state.category === 'All' || state.category === 'Performance';
      if (!browsingPerformance) return small;
      const searching = state.query.trim().length > 0;
      if (state.subcategory !== 'All') return small.concat(filesForPerformance(state.subcategory));
      if (searching || state.loadAllPerformance) return small.concat(filesForPerformance('All'));
      return small;
    }

    async function ensureNeeded() {
      const started = performance.now();
      state.loadingNote = 'Loading parts…';
      if (els.status) els.status.textContent = state.loadingNote;
      await loadFiles(neededFiles());
      state.loadingNote = '';
      render();
      const stamp = window.STB_TIMING[section] || {};
      if (!state.seedMarked) {
        stamp.seedMs = Math.round(performance.now() - state.startedAt);
        state.seedMarked = true;
      }
      stamp.fullMs = Math.round(performance.now() - state.startedAt);
      stamp.lastLoadMs = Math.round(performance.now() - started);
      stamp.count = state.parts.length;
      window.STB_TIMING[section] = stamp;
      if (!state.initialSettled) {
        state.initialSettled = true;
        window.dispatchEvent(new CustomEvent('stb-catalog-settled', { detail: { section: section } }));
      }
    }

    function applyHash() {
      const filter = HASH_FILTERS[hashId()];
      if (!filter || filter.section !== section) return;
      state.category = filter.category;
      state.subcategory = filter.subcategory || 'All';
      state.loadAllPerformance = false;
      if (state.category === 'Performance' && state.subcategory === 'All' && state.index) {
        const first = subcategoriesFor(state.index, section)[0];
        if (first) state.subcategory = first.name;
      }
      state.page = 1;
    }

    if (els.search) {
      let timer = 0;
      els.search.addEventListener('input', () => {
        window.clearTimeout(timer);
        timer = window.setTimeout(() => {
          state.query = els.search.value;
          state.page = 1;
          render();
          if (state.query.trim()) {
            state.subcategory = state.subcategory;
            ensureNeeded();
          }
        }, 160);
      });
    }

    window.addEventListener('hashchange', () => {
      applyHash();
      render();
      ensureNeeded();
    });

    state.startedAt = performance.now();
    window.STB_TIMING = window.STB_TIMING || {};
    dataApi.loadIndex(base).then(async (index) => {
      state.index = index;
      applyHash();
      await loadFiles(filesForSmall());
      state.seedMarked = false;
      window.STB_TIMING[section] = { seedMs: Math.round(performance.now() - state.startedAt), count: state.parts.length };
      state.seedMarked = true;
      state.loadingNote = '';
      render();
      ensureNeeded();
    }).catch((error) => {
      if (els.status) els.status.textContent = error.message;
      if (!state.initialSettled) {
        state.initialSettled = true;
        window.dispatchEvent(new CustomEvent('stb-catalog-settled', { detail: { section: section, error: true } }));
      }
    });
  }

  document.querySelectorAll('[data-catalog-section]').forEach(mount);
})();
