// Loaded only by the offline browser harness.
(() => {
  const panel = document.createElement('section');
  panel.style.cssText = 'padding:20px;background:#142731;color:white;overflow-wrap:anywhere';
  panel.innerHTML = `<h2>Offline pilot · no charges</h2>
    <p>Use VIC PILOTGT or PILOTGTS. All payment and AI responses are simulated.</p>
    <form hidden><h3></h3><label><input required type="checkbox"><span></span></label>
      <select aria-label="Test offer" style="width:100%;min-height:48px"></select>
      <button style="min-height:48px">Simulate checkout and generate report</button>
    </form><output role="status"></output><h3>My Garage</h3><ul></ul>`;
  panel.id = 'pilot';
  document.querySelector('#regoPanel').parentNode.after(panel);
  const form = panel.querySelector('form'), offer = panel.querySelector('select');
  const output = panel.querySelector('output');
  const submit = form.querySelector('button');
  let selected;
  async function garage() {
    const rows = await (await fetch('/pilot-garage')).json();
    panel.querySelector('ul').replaceChildren(...rows.map(row => {
      const li = document.createElement('li');
      li.textContent = row;
      return li;
    }));
  }
  garage();
  function reset() {
    selected = null;
    form.hidden = true;
    output.textContent = '';
  }
  for (const id of ['regoNumber','regoState','regoLookup']) {
    document.getElementById(id).addEventListener(id === 'regoLookup' ? 'click' : 'input', reset, true);
  }
  document.addEventListener('shop:vehicle-choice', event => {
    if (!event.detail.pilot) return;
    event.preventDefault();
    selected = event.detail.pilot;
    form.hidden = false;
    form.querySelector('input').checked = false;
    form.querySelector('h3').textContent = selected.label;
    form.querySelector('span').textContent = selected.name;
    offer.replaceChildren(...Object.entries(selected.offers).map(([id,label]) => new Option(label,id)));
    panel.scrollIntoView({block:'center'});
  });
  form.onsubmit = async event => {
    event.preventDefault();
    if (!selected || submit.disabled) return;
    const vehicle = selected;
    submit.disabled = true;
    try {
      const res = await fetch('/pilot-order', {method:'POST',body:JSON.stringify({
        plate:vehicle.plate, part:vehicle.part, offer:offer.value
      })});
      if (!res.ok) throw new Error();
      const report = await res.json();
      if (selected === vehicle) output.textContent = report;
      await garage();
    } catch {
      if (selected === vehicle) output.textContent = 'Report unavailable. Check the pilot and selected upgrade.';
    } finally { submit.disabled = false; }
  };
})();
