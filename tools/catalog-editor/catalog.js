/* Admin catalogue editor. Drafts stay in localStorage. Publishing is a downloaded file. */
(function () {
  const cards = window.stbPartCard;
  const dataApi = window.stbCatalogData;
  const PAGE = 24;
  const CATEGORIES = ['Chopper', 'Harley-Davidson', 'Holley', 'Car parts', 'Performance'];
  const LOCKED_SECTION = {
    Chopper: 'motorbike',
    'Harley-Davidson': 'motorbike',
    Holley: 'car',
    'Car parts': 'car'
  };
  const SOURCES = [
    { id: 'catalogue', label: "Shannon's catalogue", kind: 'catalogue', filename: 'catalog.json' },
    { id: 'autobahn', label: 'Autobahn items', kind: 'builder', url: '../../frontend/builders/autobahn.json', filename: 'autobahn.json' },
    { id: 'supercheap-auto', label: 'Supercheap Auto items', kind: 'builder', url: '../../frontend/builders/supercheap-auto.json', filename: 'supercheap-auto.json' },
    { id: 'superspares', label: 'Superspares items', kind: 'builder', url: '../../frontend/builders/superspares.json', filename: 'superspares.json' },
    { id: 'automotive-superstore', label: 'Automotive Superstore items', kind: 'builder', url: '../../frontend/builders/automotive-superstore.json', filename: 'automotive-superstore.json' }
  ];

  const els = {
    source: document.getElementById('source'),
    search: document.getElementById('search'),
    filterCategory: document.getElementById('filterCategory'),
    filterSubcategory: document.getElementById('filterSubcategory'),
    filterSection: document.getElementById('filterSection'),
    bulkDelete: document.getElementById('bulkDelete'),
    banner: document.getElementById('draftBanner'),
    status: document.getElementById('status'),
    list: document.getElementById('list'),
    pager: document.getElementById('pager'),
    form: document.getElementById('editor'),
    title: document.getElementById('editorTitle'),
    name: document.getElementById('fieldName'),
    category: document.getElementById('fieldCategory'),
    subcategory: document.getElementById('fieldSubcategory'),
    section: document.getElementById('fieldSection'),
    price: document.getElementById('fieldPrice'),
    description: document.getElementById('fieldDescription'),
    photo: document.getElementById('fieldPhoto'),
    photoFile: document.getElementById('fieldPhotoFile'),
    photoPreview: document.getElementById('photoPreview'),
    buy: document.getElementById('fieldBuy'),
    example: document.getElementById('fieldExample'),
    generated: document.getElementById('fieldGenerated'),
    save: document.getElementById('savePart'),
    cancel: document.getElementById('cancelEdit'),
    preview: document.getElementById('preview'),
    download: document.getElementById('download'),
    template: document.getElementById('template'),
    importFile: document.getElementById('importFile'),
    discard: document.getElementById('discard')
  };

  const state = {
    source: SOURCES[0],
    profile: null,
    pricingNote: 'Example pricing. These figures are placeholders until they are updated. Not a quote.',
    subcategories: [],
    base: [],
    parts: [],
    draft: emptyDraft(),
    page: 1,
    editingId: '',
    pendingPhoto: ''
  };

  function emptyDraft() {
    return { deleted: [], upserts: {}, order: null };
  }

  function draftKey() {
    return 'stb-admin-draft-v1:' + state.source.id;
  }

  function isDirty() {
    return state.draft.deleted.length > 0 || Object.keys(state.draft.upserts).length > 0 || Array.isArray(state.draft.order);
  }

  function readDraft() {
    try {
      const raw = JSON.parse(localStorage.getItem(draftKey()) || 'null');
      if (!raw || typeof raw !== 'object') return emptyDraft();
      return {
        deleted: Array.isArray(raw.deleted) ? raw.deleted : [],
        upserts: raw.upserts && typeof raw.upserts === 'object' ? raw.upserts : {},
        order: Array.isArray(raw.order) ? raw.order : null,
        savedAt: raw.savedAt || ''
      };
    } catch (error) {
      return emptyDraft();
    }
  }

  function saveDraft() {
    const payload = {
      savedAt: new Date().toISOString(),
      deleted: state.draft.deleted,
      upserts: state.draft.upserts,
      order: state.draft.order
    };
    try {
      localStorage.setItem(draftKey(), JSON.stringify(payload));
      els.banner.hidden = false;
      els.banner.textContent = 'Unpublished draft in this browser (' + payload.savedAt.slice(0, 16).replace('T', ' ') + '). The public site still uses the repo files until you download and your assistant commits them.';
    } catch (error) {
      els.banner.hidden = false;
      els.banner.textContent = 'This browser could not store the whole draft. Download the file before you leave this page.';
    }
  }

  function applyDraft(base, draft) {
    const deleted = new Set(draft.deleted || []);
    const upserts = draft.upserts || {};
    const map = new Map();
    base.forEach((part) => {
      if (deleted.has(part.id)) return;
      map.set(part.id, upserts[part.id] ? Object.assign({}, part, upserts[part.id]) : part);
    });
    Object.keys(upserts).forEach((id) => {
      if (!deleted.has(id)) map.set(id, upserts[id]);
    });
    const list = [...map.values()];
    if (Array.isArray(draft.order) && draft.order.length) {
      const rank = new Map(draft.order.map((id, index) => [id, index]));
      list.sort((a, b) => (rank.has(a.id) ? rank.get(a.id) : 1000000) - (rank.has(b.id) ? rank.get(b.id) : 1000000));
    }
    return list;
  }

  function filtered() {
    const query = els.search.value.trim().toLowerCase();
    const category = els.filterCategory.value;
    const subcategory = els.filterSubcategory.value;
    const section = els.filterSection.value;
    return state.parts.filter((part) => {
      if (category !== 'All' && part.category !== category) return false;
      if (subcategory !== 'All' && (part.subcategory || '') !== subcategory) return false;
      if (section !== 'All' && part.section !== section) return false;
      if (!query) return true;
      return `${part.name} ${part.description || ''} ${part.subcategory || ''}`.toLowerCase().includes(query);
    });
  }

  function fillSelect(select, values, current, allLabel) {
    const options = (allLabel ? [{ value: 'All', label: allLabel }] : []).concat(values.map((value) => (
      typeof value === 'string' ? { value, label: value } : value
    )));
    select.innerHTML = options.map((option) => `<option value="${cards.esc(option.value)}">${cards.esc(option.label)}</option>`).join('');
    select.value = options.some((option) => option.value === current) ? current : (options[0] ? options[0].value : '');
  }

  function knownSubs() {
    const found = new Set(state.subcategories);
    state.parts.forEach((part) => { if (part.subcategory) found.add(part.subcategory); });
    return [...found];
  }

  function renderFilters() {
    fillSelect(els.filterCategory, CATEGORIES, els.filterCategory.value || 'All', 'All categories');
    fillSelect(els.filterSubcategory, knownSubs(), els.filterSubcategory.value || 'All', 'All subcategories');
  }

  function renderList() {
    const rows = filtered();
    const pages = Math.max(1, Math.ceil(rows.length / PAGE));
    if (state.page > pages) state.page = pages;
    const start = (state.page - 1) * PAGE;
    const slice = rows.slice(start, start + PAGE);
    els.list.innerHTML = slice.map((part) => `
      <article class="admin-row">
        <div>
          <strong>${cards.esc(part.name)}</strong>
          <small>${cards.esc(part.category)}${part.subcategory ? ' · ' + cards.esc(part.subcategory) : ''} · ${cards.esc(part.section)} · ${cards.esc(cards.money(part.price))}${part.generated ? ' · generated' : ''}</small>
        </div>
        <div class="admin-row-actions">
          <button type="button" data-edit="${cards.esc(part.id)}">Edit</button>
          <button type="button" data-up="${cards.esc(part.id)}">Up</button>
          <button type="button" data-down="${cards.esc(part.id)}">Down</button>
          <button type="button" data-remove="${cards.esc(part.id)}">Remove</button>
        </div>
      </article>`).join('') || '<p class="catalog-empty">No parts match.</p>';
    els.list.querySelectorAll('button').forEach((button) => {
      button.addEventListener('click', () => {
        if (button.hasAttribute('data-edit')) startEdit(button.getAttribute('data-edit'));
        if (button.hasAttribute('data-up')) move(button.getAttribute('data-up'), -1);
        if (button.hasAttribute('data-down')) move(button.getAttribute('data-down'), 1);
        if (button.hasAttribute('data-remove')) removePart(button.getAttribute('data-remove'));
      });
    });
    const from = rows.length ? start + 1 : 0;
    const to = Math.min(start + PAGE, rows.length);
    const generated = rows.filter((part) => part.example && part.generated).length;
    els.status.textContent = `Showing ${from}–${to} of ${rows.length} in this filter. ${state.parts.length} in this file. ${generated} generated examples in this filter.`;
    const pageButtons = [];
    const windowStart = Math.max(1, state.page - 2);
    const windowEnd = Math.min(pages, windowStart + 4);
    for (let page = windowStart; page <= windowEnd; page += 1) pageButtons.push(`<button type="button" class="${page === state.page ? 'active' : ''}" data-page="${page}">${page}</button>`);
    els.pager.innerHTML = `<button type="button" data-page="prev" ${state.page === 1 ? 'disabled' : ''}>Previous</button>${pageButtons.join('')}<button type="button" data-page="next" ${state.page === pages ? 'disabled' : ''}>Next</button><span>Page ${state.page} of ${pages}</span>`;
    els.pager.querySelectorAll('button').forEach((button) => {
      button.addEventListener('click', () => {
        const value = button.getAttribute('data-page');
        if (value === 'prev') state.page = Math.max(1, state.page - 1);
        else if (value === 'next') state.page += 1;
        else state.page = Number(value);
        renderList();
      });
    });
  }

  function formPart() {
    const existing = state.parts.find((part) => part.id === state.editingId);
    const photo = state.pendingPhoto || els.photo.value.trim() || (existing && existing.photo) || '';
    return {
      id: state.editingId || ('custom-' + Date.now().toString(36)),
      name: els.name.value.trim(),
      category: els.category.value,
      subcategory: els.category.value === 'Performance' ? els.subcategory.value : '',
      price: Math.max(0, Math.round(Number(els.price.value) || 0)),
      description: els.description.value.trim(),
      photo,
      section: els.section.value === 'motorbike' ? 'motorbike' : 'car',
      example: els.example.checked,
      generated: els.generated.checked,
      buyLink: els.buy.value.trim()
    };
  }

  function renderPreview() {
    const part = formPart();
    if (!part.name) {
      els.preview.innerHTML = '<p class="catalog-empty">The preview appears as you fill in the form.</p>';
      return;
    }
    els.preview.innerHTML = cards.card(part, '../');
    const image = els.photoPreview;
    const src = cards.photo(part, '../');
    image.src = src;
    image.hidden = false;
  }

  function startEdit(id) {
    const part = state.parts.find((item) => item.id === id);
    if (!part) return;
    state.editingId = id;
    state.pendingPhoto = part.photo && String(part.photo).startsWith('data:') ? part.photo : '';
    els.title.textContent = 'Edit part';
    els.save.textContent = 'Save changes';
    els.name.value = part.name || '';
    els.category.value = CATEGORIES.includes(part.category) ? part.category : 'Car parts';
    syncSectionLock();
    fillSubcategoryField(part.subcategory || '');
    els.section.value = part.section === 'motorbike' ? 'motorbike' : 'car';
    els.price.value = part.price ?? 0;
    els.description.value = part.description || '';
    els.photo.value = state.pendingPhoto ? '' : (part.photo || '');
    els.photo.placeholder = state.pendingPhoto ? 'Embedded image' : 'catalog/placeholders/generic.svg';
    els.buy.value = part.buyLink || '';
    els.example.checked = !!part.example;
    els.generated.checked = !!part.generated;
    renderPreview();
    els.form.scrollIntoView({ block: 'start' });
  }

  function clearForm() {
    state.editingId = '';
    state.pendingPhoto = '';
    els.form.reset();
    els.example.checked = true;
    els.generated.checked = false;
    els.title.textContent = 'Add a part';
    els.save.textContent = 'Add part';
    els.photo.placeholder = 'catalog/placeholders/generic.svg';
    els.photoPreview.hidden = true;
    syncSectionLock();
    renderPreview();
  }

  function touch(part) {
    state.draft.upserts[part.id] = part;
    state.draft.deleted = state.draft.deleted.filter((id) => id !== part.id);
    saveDraft();
  }

  function removePart(id) {
    const part = state.parts.find((item) => item.id === id);
    if (!part || !confirm('Remove "' + part.name + '" from this draft?')) return;
    state.parts = state.parts.filter((item) => item.id !== id);
    if (!state.draft.deleted.includes(id)) state.draft.deleted.push(id);
    delete state.draft.upserts[id];
    if (state.editingId === id) clearForm();
    saveDraft();
    renderList();
  }

  function move(id, direction) {
    const rows = filtered();
    const index = rows.findIndex((part) => part.id === id);
    const other = rows[index + direction];
    if (!other) return;
    const from = state.parts.findIndex((part) => part.id === id);
    const to = state.parts.findIndex((part) => part.id === other.id);
    const copy = state.parts.slice();
    const hold = copy[from];
    copy[from] = copy[to];
    copy[to] = hold;
    state.parts = copy;
    state.draft.order = state.parts.map((part) => part.id);
    saveDraft();
    renderList();
  }

  function syncSectionLock() {
    const locked = LOCKED_SECTION[els.category.value];
    const performance = els.category.value === 'Performance';
    els.subcategory.disabled = !performance;
    if (locked) {
      els.section.value = locked;
      els.section.disabled = true;
    } else {
      els.section.disabled = false;
      if (performance && els.subcategory.value === 'Motorbike performance') els.section.value = 'motorbike';
    }
  }

  function fillSubcategoryField(selected) {
    const values = knownSubs();
    if (selected && !values.includes(selected)) values.push(selected);
    fillSelect(els.subcategory, values.length ? values : ['Motorbike performance'], selected || values[0] || 'Motorbike performance');
  }

  async function loadSource(source) {
    const started = performance.now();
    state.source = source;
    state.draft = readDraft();
    els.download.textContent = 'Download ' + source.filename;
    els.status.textContent = 'Loading ' + source.label + '…';
    if (source.kind === 'catalogue') {
      const index = await dataApi.loadIndex('../../frontend/');
      state.pricingNote = index.pricingNote || state.pricingNote;
      state.subcategories = ((index.categories || []).find((category) => category.name === 'Performance') || {}).subcategories || [];
      state.subcategories = state.subcategories.map((sub) => sub.name);
      const files = [];
      (index.categories || []).forEach((category) => {
        if (category.file) files.push(category.file);
        (category.subcategories || []).forEach((sub) => files.push(sub.file));
      });
      const groups = await Promise.all(files.map((file) => dataApi.loadParts('../', file)));
      state.profile = null;
      state.base = groups.flat();
    } else {
      const response = await fetch(source.url);
      if (!response.ok) throw new Error('Could not load ' + source.filename);
      const doc = await response.json();
      state.profile = Object.assign({}, doc);
      delete state.profile.parts;
      state.pricingNote = doc.pricingNote || state.pricingNote;
      state.base = Array.isArray(doc.parts) ? doc.parts : [];
      state.subcategories = [...new Set(state.base.map((part) => part.subcategory).filter(Boolean))];
    }
    state.parts = applyDraft(state.base, state.draft);
    state.page = 1;
    renderFilters();
    fillSelect(els.category, CATEGORIES, 'Car parts');
    fillSubcategoryField('Engine internals');
    syncSectionLock();
    els.banner.hidden = !isDirty();
    if (isDirty()) {
      els.banner.textContent = 'Showing your unpublished draft from this browser. The public site still uses the repo files.';
    }
    renderList();
    renderPreview();
    window.STB_ADMIN_TIMING = {
      loadMs: Math.round(performance.now() - started),
      count: state.parts.length,
      source: source.id
    };
  }

  function download(filename, text, type) {
    const blob = new Blob([text], { type: type || 'application/json' });
    const link = document.createElement('a');
    link.href = URL.createObjectURL(blob);
    link.download = filename;
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  }

  function parseCsv(text) {
    const rows = [];
    let row = [];
    let cell = '';
    let quoted = false;
    for (let i = 0; i < text.length; i += 1) {
      const ch = text[i];
      if (quoted) {
        if (ch === '"') {
          if (text[i + 1] === '"') { cell += '"'; i += 1; }
          else quoted = false;
        } else cell += ch;
      } else if (ch === '"') quoted = true;
      else if (ch === ',') { row.push(cell); cell = ''; }
      else if (ch === '\n') { row.push(cell); rows.push(row); row = []; cell = ''; }
      else if (ch !== '\r') cell += ch;
    }
    if (cell.length || row.length) { row.push(cell); rows.push(row); }
    return rows.filter((item) => item.some((value) => String(value).trim()));
  }

  function partsFromImport(text, filename) {
    if (filename.toLowerCase().endsWith('.csv') || text.trim().startsWith('id,')) {
      const table = parseCsv(text);
      const header = table.shift().map((value) => value.trim());
      return table.map((columns) => {
        const record = {};
        header.forEach((key, index) => { record[key] = columns[index] || ''; });
        return {
          id: record.id || ('import-' + Date.now().toString(36) + '-' + Math.random().toString(36).slice(2, 6)),
          name: record.name || 'Untitled',
          category: CATEGORIES.includes(record.category) ? record.category : 'Car parts',
          subcategory: record.subcategory || '',
          price: Math.max(0, Math.round(Number(record.price) || 0)),
          description: record.description || '',
          photo: record.photo || '',
          section: record.section === 'motorbike' ? 'motorbike' : 'car',
          example: record.example !== 'false',
          generated: record.generated === 'true',
          buyLink: record.buyLink || ''
        };
      });
    }
    const data = JSON.parse(text);
    const parts = Array.isArray(data) ? data : data.parts;
    if (!Array.isArray(parts)) throw new Error('JSON needs a parts array');
    return parts;
  }

  els.source.innerHTML = SOURCES.map((source) => `<option value="${source.id}">${cards.esc(source.label)}</option>`).join('');
  fillSelect(els.category, CATEGORIES, 'Car parts');

  els.source.addEventListener('change', () => {
    if (isDirty() && !confirm('Switch files? This browser keeps a separate draft for each one.')) {
      els.source.value = state.source.id;
      return;
    }
    const next = SOURCES.find((source) => source.id === els.source.value);
    loadSource(next).catch((error) => { els.status.textContent = error.message; });
  });

  let searchTimer = 0;
  els.search.addEventListener('input', () => {
    window.clearTimeout(searchTimer);
    searchTimer = window.setTimeout(() => { state.page = 1; renderList(); }, 160);
  });
  [els.filterCategory, els.filterSubcategory, els.filterSection].forEach((select) => {
    select.addEventListener('change', () => { state.page = 1; renderList(); });
  });

  els.bulkDelete.addEventListener('click', () => {
    const victims = filtered().filter((part) => part.example && part.generated);
    if (!victims.length) {
      els.status.textContent = 'No generated example parts in this filter.';
      return;
    }
    if (!confirm('Delete ' + victims.length + ' generated example parts from this draft? Hand-added parts stay. The public site does not change until you download and the file is committed.')) return;
    const ids = new Set(victims.map((part) => part.id));
    state.parts = state.parts.filter((part) => !ids.has(part.id));
    victims.forEach((part) => {
      if (!state.draft.deleted.includes(part.id)) state.draft.deleted.push(part.id);
      delete state.draft.upserts[part.id];
    });
    if (Array.isArray(state.draft.order)) state.draft.order = state.draft.order.filter((id) => !ids.has(id));
    saveDraft();
    renderList();
  });

  els.category.addEventListener('change', () => { syncSectionLock(); renderPreview(); });
  els.subcategory.addEventListener('change', () => {
    if (els.category.value === 'Performance' && els.subcategory.value === 'Motorbike performance') els.section.value = 'motorbike';
    renderPreview();
  });
  ['input', 'change'].forEach((eventName) => {
    els.form.addEventListener(eventName, (event) => {
      if (event.target === els.photoFile) return;
      renderPreview();
    });
  });

  els.photoFile.addEventListener('change', () => {
    const file = els.photoFile.files && els.photoFile.files[0];
    if (!file) return;
    if (!file.type.startsWith('image/')) {
      els.status.textContent = 'Choose an image file.';
      return;
    }
    const reader = new FileReader();
    reader.onload = () => {
      const image = new Image();
      image.onload = () => {
        const scale = Math.min(1, 800 / Math.max(image.width, image.height));
        const canvas = document.createElement('canvas');
        canvas.width = Math.max(1, Math.round(image.width * scale));
        canvas.height = Math.max(1, Math.round(image.height * scale));
        canvas.getContext('2d').drawImage(image, 0, 0, canvas.width, canvas.height);
        state.pendingPhoto = canvas.toDataURL('image/jpeg', 0.72);
        els.photo.value = '';
        els.photo.placeholder = 'Embedded image';
        renderPreview();
      };
      image.src = String(reader.result);
    };
    reader.readAsDataURL(file);
  });

  els.form.addEventListener('submit', (event) => {
    event.preventDefault();
    const part = formPart();
    if (!part.name || !part.description) return;
    const index = state.parts.findIndex((item) => item.id === part.id);
    if (index >= 0) state.parts[index] = part;
    else state.parts.unshift(part);
    touch(part);
    clearForm();
    state.page = 1;
    renderList();
    els.status.textContent = 'Saved in this browser\'s draft.';
  });
  els.cancel.addEventListener('click', clearForm);

  els.download.addEventListener('click', () => {
    const source = state.source;
    let payload;
    if (source.kind === 'builder') {
      payload = Object.assign({}, state.profile || {}, { parts: state.parts });
    } else {
      payload = { pricingNote: state.pricingNote, parts: state.parts };
    }
    download(source.filename, JSON.stringify(payload));
  });

  els.template.addEventListener('click', () => {
    download('catalog-template.csv', 'id,name,category,subcategory,price,description,photo,section,example,generated,buyLink\n,Example part name,Car parts,,120,Short example description,,car,true,false,\n', 'text/csv');
  });

  els.importFile.addEventListener('change', async () => {
    const file = els.importFile.files && els.importFile.files[0];
    if (!file) return;
    try {
      const imported = partsFromImport(await file.text(), file.name);
      if (!confirm('Replace this draft with ' + imported.length + ' imported parts?')) return;
      const currentIds = new Set(state.base.map((part) => part.id));
      state.parts = imported;
      state.draft = {
        deleted: state.base.map((part) => part.id).filter((id) => !imported.some((part) => part.id === id)),
        upserts: {},
        order: imported.map((part) => part.id)
      };
      imported.forEach((part) => {
        if (!currentIds.has(part.id) || JSON.stringify(state.base.find((item) => item.id === part.id)) !== JSON.stringify(part)) {
          state.draft.upserts[part.id] = part;
        }
      });
      saveDraft();
      state.page = 1;
      renderFilters();
      renderList();
      els.status.textContent = 'Imported ' + imported.length + ' parts into this browser\'s draft.';
    } catch (error) {
      els.status.textContent = error.message;
    }
    els.importFile.value = '';
  });

  els.discard.addEventListener('click', () => {
    if (!confirm('Discard the unpublished draft for this file and reload the repo copy?')) return;
    localStorage.removeItem(draftKey());
    loadSource(state.source).catch((error) => { els.status.textContent = error.message; });
  });

  loadSource(SOURCES[0]).catch((error) => { els.status.textContent = error.message; });
})();
