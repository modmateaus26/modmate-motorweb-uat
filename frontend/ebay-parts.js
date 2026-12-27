/* Isolated eBay Australia parts panel. Reads the selected vehicle and
   calls /api/vehicle-parts. Does not edit catalogue data files. */
(function () {
  'use strict';

  var CATEGORIES = [
    { id: 'brakes', label: 'Brakes' },
    { id: 'suspension', label: 'Suspension' },
    { id: 'intake', label: 'Intake' },
    { id: 'exhaust', label: 'Exhaust' },
    { id: 'lighting', label: 'Lighting' },
    { id: 'wheels', label: 'Wheels' },
    { id: 'cooling', label: 'Cooling' },
    { id: 'filters', label: 'Filters' }
  ];
  var STORE_KEY = 'shopthebuild-selected-vehicle';
  var roots = document.querySelectorAll('[data-ebay-parts]');
  if (!roots.length) return;

  function endpoint() {
    return String(window.shopTheBuildEbayPartsEndpoint || 'https://api.shopthebuild.com.au/api/vehicle-parts');
  }

  function esc(value) {
    return String(value == null ? '' : value).replace(/[&<>"']/g, function (ch) {
      return ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[ch];
    });
  }

  function yearsFrom(value) {
    return String(value || '').match(/(?:18|19|20)\d{2}/g) || [];
  }

  function yearFrom(value) {
    var years = yearsFrom(value);
    return years.length ? years[years.length - 1] : '';
  }

  function readStored() {
    try {
      var raw = sessionStorage.getItem(STORE_KEY);
      var data = raw ? JSON.parse(raw) : null;
      if (data && data.make && data.model && data.year) return data;
    } catch (error) {}
    return null;
  }

  function storeVehicle(vehicle) {
    try { sessionStorage.setItem(STORE_KEY, JSON.stringify(vehicle)); } catch (error) {}
  }

  function pageVehicle() {
    var makeEl = document.getElementById('make');
    var modelEl = document.getElementById('model');
    var yearEl = document.getElementById('year');
    var engineEl = document.getElementById('engine');
    var make = makeEl && makeEl.value ? makeEl.value.trim() : '';
    var model = modelEl && modelEl.value ? modelEl.value.trim() : '';
    var year = '';
    if (window.__shopMatch && window.__shopMatch.buildYear) year = String(window.__shopMatch.buildYear);
    if (!year && yearEl) year = yearFrom(yearEl.value);
    var engine = engineEl && engineEl.value ? engineEl.value.trim() : '';
    if (/confirm|varies|user-entered|not checked/i.test(engine)) engine = '';
    if (make && model && year) return { make: make, model: model, year: year, engine: engine };
    return readStored();
  }

  function money(part) {
    if (!part.price) return 'Check price on eBay';
    var currency = part.currency || 'AUD';
    if (currency === 'AUD') return 'A$' + part.price;
    return currency + ' ' + part.price;
  }

  function card(part) {
    var image = part.image
      ? '<img src="' + esc(part.image) + '" alt="" width="640" height="480" loading="lazy" decoding="async">'
      : '<img src="catalog/placeholders/generic.svg" alt="" width="640" height="480" loading="lazy" decoding="async">';
    var match = part.compatibilityMatch === 'EXACT' ? 'Exact fitment match' : 'Possible fitment match';
    return '<article class="ebay-parts-card">' + image +
      '<div class="ebay-body">' +
      '<p class="ebay-parts-kicker">' + esc(match) + (part.condition ? ' · ' + esc(part.condition) : '') + '</p>' +
      '<h3>' + esc(part.title) + '</h3>' +
      '<p class="ebay-parts-price">' + esc(money(part)) + '</p>' +
      '<a class="ebay-buy" href="' + esc(part.url) + '" target="_blank" rel="sponsored noopener">View on eBay Australia</a>' +
      '</div></article>';
  }

  roots.forEach(function (root) {
    var state = {
      category: 'brakes',
      vehicle: pageVehicle() || { make: '', model: '', year: '', engine: '' },
      enabled: null,
      requestId: 0,
      lastQuery: '',
      timer: 0
    };

    function hide() {
      root.hidden = true;
      root.innerHTML = '';
    }

    function vehicleLabel() {
      if (!state.vehicle.make || !state.vehicle.model || !state.vehicle.year) return 'your car';
      return state.vehicle.year + ' ' + state.vehicle.make + ' ' + state.vehicle.model;
    }

    function renderShell() {
      if (root.querySelector('[data-ebay-grid]')) {
        syncShell();
        return;
      }
      var chips = CATEGORIES.map(function (item) {
        return '<button type="button" data-ebay-category="' + item.id + '"' +
          (item.id === state.category ? ' class="is-active"' : '') + '>' + item.label + '</button>';
      }).join('');
      root.hidden = false;
      root.innerHTML =
        '<p class="eyebrow">EBAY AUSTRALIA</p>' +
        '<h2>Parts for your car (via eBay)</h2>' +
        '<p class="ebay-lead" data-ebay-lead></p>' +
        '<p class="ebay-disclosure">ShopTheBuild may earn a commission if you buy through an eBay Australia link. <a href="affiliate-disclosure.html">Affiliate disclosure</a>.</p>' +
        '<div class="ebay-parts-fields">' +
        '<label>Make<input data-ebay-field="make" maxlength="60" autocomplete="off"></label>' +
        '<label>Model<input data-ebay-field="model" maxlength="80" autocomplete="off"></label>' +
        '<label>Year<input data-ebay-field="year" inputmode="numeric" maxlength="4" autocomplete="off"></label>' +
        '</div>' +
        '<div class="ebay-parts-chips" role="group" aria-label="Parts categories">' + chips + '</div>' +
        '<p class="ebay-status" data-ebay-status role="status"></p>' +
        '<div class="ebay-parts-grid" data-ebay-grid></div>';
      syncShell();
    }

    function syncShell() {
      var lead = root.querySelector('[data-ebay-lead]');
      if (lead) {
        lead.textContent = 'Aftermarket listings from eBay Australia for ' + vehicleLabel() +
          '. Confirm year, engine and trim on the listing before you buy.';
      }
      ['make', 'model', 'year'].forEach(function (name) {
        var input = root.querySelector('[data-ebay-field="' + name + '"]');
        if (input && input.value !== (state.vehicle[name] || '')) input.value = state.vehicle[name] || '';
      });
      root.querySelectorAll('[data-ebay-category]').forEach(function (button) {
        button.classList.toggle('is-active', button.getAttribute('data-ebay-category') === state.category);
      });
    }

    function setStatus(text) {
      var status = root.querySelector('[data-ebay-status]');
      if (status) status.textContent = text;
    }

    function renderParts(parts) {
      var grid = root.querySelector('[data-ebay-grid]');
      if (!grid) return;
      grid.innerHTML = parts.length ? parts.map(card).join('') : '';
    }

    function applyVehicle(next) {
      if (!next) return;
      state.vehicle = {
        make: String(next.make || '').trim(),
        model: String(next.model || '').trim(),
        year: yearFrom(next.year),
        engine: String(next.engine || '').trim()
      };
      if (state.vehicle.make && state.vehicle.model && state.vehicle.year) storeVehicle(state.vehicle);
    }

    function queryKey() {
      return [state.vehicle.make, state.vehicle.model, state.vehicle.year, state.vehicle.engine, state.category].join('|');
    }

    function load() {
      if (state.enabled === false) {
        hide();
        return;
      }
      renderShell();
      if (!state.vehicle.make || !state.vehicle.model || !state.vehicle.year) {
        setStatus('Choose a make, model and year to see eBay Australia parts for that car.');
        renderParts([]);
        return;
      }
      var key = queryKey();
      if (key === state.lastQuery && root.querySelector('[data-ebay-grid]').children.length) return;
      state.lastQuery = key;
      var requestId = ++state.requestId;
      setStatus('Looking up eBay Australia parts for ' + vehicleLabel() + '…');
      var params = new URLSearchParams({
        make: state.vehicle.make,
        model: state.vehicle.model,
        year: state.vehicle.year,
        category: state.category
      });
      if (state.vehicle.engine) params.set('engine', state.vehicle.engine);
      fetch(endpoint() + '?' + params.toString(), { headers: { Accept: 'application/json' } })
        .then(function (response) { return response.json().then(function (body) { return { ok: response.ok, body: body }; }); })
        .then(function (result) {
          if (requestId !== state.requestId) return;
          var body = result.body || {};
          if (body.enabled === false) {
            state.enabled = false;
            hide();
            return;
          }
          state.enabled = true;
          if (!result.ok) {
            setStatus(body.error || 'eBay Australia parts could not be loaded.');
            renderParts([]);
            return;
          }
          var parts = Array.isArray(body.parts) ? body.parts : [];
          setStatus(parts.length
            ? 'Showing ' + parts.length + ' eBay Australia listing' + (parts.length === 1 ? '' : 's') + ' for ' + vehicleLabel() + '.'
            : 'No eBay Australia listings matched ' + vehicleLabel() + ' in this category.');
          renderParts(parts);
        })
        .catch(function () {
          if (requestId !== state.requestId) return;
          setStatus('eBay Australia parts could not be loaded.');
          renderParts([]);
        });
    }

    function scheduleLoad() {
      clearTimeout(state.timer);
      state.timer = setTimeout(load, 250);
    }

    function probeThenLoad() {
      fetch(endpoint(), { headers: { Accept: 'application/json' } })
        .then(function (response) { return response.json(); })
        .then(function (body) {
          if (!body || body.enabled === false) {
            state.enabled = false;
            hide();
            return;
          }
          state.enabled = true;
          applyVehicle(pageVehicle() || state.vehicle);
          load();
        })
        .catch(function () {
          state.enabled = false;
          hide();
        });
    }

    root.addEventListener('click', function (event) {
      var button = event.target.closest('[data-ebay-category]');
      if (!button) return;
      state.category = button.getAttribute('data-ebay-category') || 'brakes';
      state.lastQuery = '';
      load();
    });

    root.addEventListener('input', function (event) {
      var field = event.target.getAttribute('data-ebay-field');
      if (!field) return;
      state.vehicle[field] = field === 'year' ? (yearFrom(event.target.value) || event.target.value.trim()) : event.target.value.trim();
      state.lastQuery = '';
      if (state.vehicle.make && state.vehicle.model && yearFrom(state.vehicle.year)) {
        state.vehicle.year = yearFrom(state.vehicle.year);
        storeVehicle(state.vehicle);
        scheduleLoad();
        return;
      }
      clearTimeout(state.timer);
      renderShell();
      setStatus('Choose a make, model and year to see eBay Australia parts for that car.');
      renderParts([]);
    });

    ['make', 'model', 'year', 'engine'].forEach(function (id) {
      var el = document.getElementById(id);
      if (!el) return;
      el.addEventListener('change', function () {
        applyVehicle(pageVehicle());
        if (state.enabled) load();
      });
    });

    var form = document.getElementById('vehicleForm');
    if (form) {
      form.addEventListener('submit', function () {
        setTimeout(function () {
          applyVehicle(pageVehicle());
          if (state.enabled) load();
        }, 0);
      });
    }

    window.addEventListener('shopthebuild:vehicle-added', function (event) {
      applyVehicle(event.detail || {});
      if (state.enabled) load();
    });

    probeThenLoad();
  });
})();
