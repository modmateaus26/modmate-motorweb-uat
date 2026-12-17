/* Holley-style customiser. Prices come only from holley-customiser-config.js. */
(function () {
  const root = document.getElementById('holleyCustomiserRoot');
  const section = document.getElementById('holley-customiser');
  const config = window.HOLLEY_CUSTOMISER;
  if (!root || !section || !config || window.HOLLEY_CUSTOMISER_ENABLED !== true) return;
  section.hidden = false;

  const money = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD', maximumFractionDigits: 0 });
  const byId = (list, id) => list.find((item) => item.id === id) || list[0];

  function options(list, selected) {
    return list.map((item) => `<option value="${item.id}"${item.id === selected ? ' selected' : ''}>${item.label}</option>`).join('');
  }

  function jetOptions(values, selected) {
    return values.map((value) => `<option value="${value}"${value === selected ? ' selected' : ''}>${value}</option>`).join('');
  }

  root.innerHTML = `
    <div class="customiser-layout">
      <form class="customiser-form" id="holleyForm">
        <label>Model
          <select name="model">${options(config.models, config.models[0].id)}</select>
        </label>
        <label>Finish
          <select name="finish">${options(config.finishes, config.finishes[0].id)}</select>
        </label>
        <div class="jet-fields" data-jets>
          <label>Primary jet
            <select name="primary">${jetOptions(config.jets.primary, config.jets.primary[0])}</select>
          </label>
          <label>Secondary jet
            <select name="secondary">${jetOptions(config.jets.secondary, config.jets.secondary[0])}</select>
          </label>
        </div>
        <label>Fuel line size
          <select name="fuelLine">${options(config.fuelLines, config.fuelLines[0].id)}</select>
        </label>
      </form>
      <aside class="customiser-summary" aria-live="polite">
        <p class="eyebrow">LIVE SUMMARY</p>
        <h3 data-summary-name></h3>
        <p data-summary-detail></p>
        <p class="customiser-price"><small>Planning price</small><strong data-summary-price></strong></p>
        <p class="parts-lead">${config.note} ${config.affiliation}</p>
        <button type="button" class="add-mod" id="holleyAdd">Add to build</button>
        <p class="catalog-status" id="holleyStatus" role="status"></p>
        <div id="holleyBuildList"></div>
      </aside>
    </div>`;

  const form = document.getElementById('holleyForm');
  const jets = root.querySelector('[data-jets]');

  function selection() {
    const model = byId(config.models, form.model.value);
    const finish = byId(config.finishes, form.finish.value);
    const line = byId(config.fuelLines, form.fuelLine.value);
    const carb = model.kind === 'carb';
    const primary = Number(form.primary.value);
    const secondary = Number(form.secondary.value);
    const primarySteps = Math.abs(primary - config.jets.primary[0]) / 2;
    const secondarySteps = Math.abs(secondary - config.jets.secondary[0]) / 2;
    const jetPrice = carb ? (primarySteps + secondarySteps) * config.jets.pricePerStep : 0;
    const price = model.price + finish.price + line.price + jetPrice;
    const bits = [model.label, finish.label + ' finish', line.label + ' fuel line'];
    if (carb) bits.push(`primary jet ${primary}, secondary jet ${secondary}`);
    return { model, finish, line, carb, primary, secondary, price, bits };
  }

  function renderBuildList() {
    const list = document.getElementById('holleyBuildList');
    const parts = window.shopConfiguredParts ? window.shopConfiguredParts() : [];
    list.innerHTML = parts.length ? `<p class="parts-lead">In this browser's build</p><ul class="build-saved">${parts.map((part) => (
      `<li><span>${part.n}</span> <button type="button" data-remove="${part.n.replace(/"/g, '&quot;')}">Remove</button></li>`
    )).join('')}</ul>` : '';
    list.querySelectorAll('[data-remove]').forEach((button) => {
      button.addEventListener('click', () => {
        if (window.shopRemoveConfiguredPart) window.shopRemoveConfiguredPart(button.getAttribute('data-remove'));
        renderBuildList();
        document.getElementById('holleyStatus').textContent = 'Removed from this browser\'s build.';
      });
    });
  }

  function render() {
    const chosen = selection();
    jets.hidden = !chosen.carb;
    root.querySelector('[data-summary-name]').textContent = chosen.bits[0];
    root.querySelector('[data-summary-detail]').textContent = chosen.bits.join(' · ');
    root.querySelector('[data-summary-price]').textContent = money.format(chosen.price);
  }

  form.addEventListener('change', render);
  form.addEventListener('input', render);
  document.getElementById('holleyAdd').addEventListener('click', () => {
    const chosen = selection();
    const name = `Holley-style ${chosen.bits.join(', ')}`;
    const description = `${config.note} ${config.affiliation} Planning configuration only. Planning price ${money.format(chosen.price)}. No part number is assigned.`;
    const result = window.shopAddConfiguredPart ? window.shopAddConfiguredPart({
      name,
      description,
      query: chosen.model.kind === 'carb' ? 'carburettor' : chosen.model.label
    }) : { ok: false };
    const status = document.getElementById('holleyStatus');
    if (!result.ok && result.reason === 'already') {
      status.textContent = 'That configuration is already in this browser\'s build.';
    } else if (result.ok && result.inPlanner) {
      status.textContent = 'Added to the open car build. The planner lists it as example pricing, not a quote.';
    } else if (result.ok) {
      status.textContent = 'Saved in this browser. Look up a car and it will be added to the performance planner.';
    } else {
      status.textContent = 'Could not add that configuration.';
    }
    renderBuildList();
  });

  render();
  renderBuildList();
})();
