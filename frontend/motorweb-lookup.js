(() => {
  const endpoint = window.shopTheBuildMotorWebEndpoint;
  if (!endpoint) return;
  const plate = document.getElementById('regoNumber');
  const state = document.getElementById('regoState');
  const button = document.getElementById('regoLookup');
  const status = document.getElementById('regoStatus');
  plate.maxLength = 32;
  plate.parentNode.firstChild.textContent = 'Registration or VIN';
  button.textContent = 'Look up vehicle';
  status.textContent = 'Enter your registration or VIN and choose your state.';
  let sequence = 0, active;
  function clearResults() {
    sequence++;
    active?.abort();
    window.shopForgetReport?.();
    document.getElementById('results').classList.add('hidden');
    status.replaceChildren();
    button.disabled = false;
  }
  state.addEventListener('change', clearResults);
  plate.addEventListener('input', clearResults);
  button.onclick = async () => {
    clearResults();
    const value = plate.value.trim().toUpperCase();
    if (!value) { status.textContent = 'Enter your registration or VIN.'; plate.focus(); return; }
    if (!/^[A-Z0-9]{1,10}$/.test(value) && !/^[A-HJ-NPR-Z0-9]{17}$/.test(value)) {
      status.textContent = 'Enter a registration of up to 10 characters or a 17-character VIN without I, O or Q.';
      return;
    }
    const id = ++sequence;
    const url = new URL(endpoint);
    url.search = new URLSearchParams(value.length === 17 ? {vin:value} : {plate:value,jurisdiction:state.value});
    status.textContent = 'Looking up vehicle…';
    button.disabled = true;
    const controller = active = new AbortController();
    const timer = setTimeout(() => controller.abort(), 25000);
    try {
      const response = await fetch(url, {credentials:'omit', cache:'no-store', referrerPolicy:'no-referrer', signal:controller.signal});
      if (!response.ok) {
        if (id === sequence) status.textContent = ({
          400:'Check your registration and state or enter a valid VIN.',
          404:'No match. Check your state or try the VIN.',
          429:'Too many lookups. Wait a minute and retry.',
          504:'Lookup timed out. Retry or enter the vehicle manually.'
        })[response.status] || 'Lookup temporarily unavailable. Retry or use manual entry.';
        return;
      }
      const data = await response.json();
      if (id !== sequence) return;

      if (!Array.isArray(data.vehicles) || data.vehicles.some(car => !car || typeof car !== 'object')) throw new Error('Vehicle lookup unavailable. Please try again.');

      status.textContent = data.vehicles.length ? 'Choose your vehicle: ' : 'No matching vehicle.';
      for (const car of data.vehicles) {
        const select = document.createElement('button');
        select.type = 'button';
        select.textContent = car['vehicle-description'] || [car.year, car.make, car.model].join(' ');
        select.onclick = () => {
          if (id !== sequence) return;
          const choice = new CustomEvent('shop:vehicle-choice', {detail:car, cancelable:true});
          if (!document.dispatchEvent(choice)) return;
          document.querySelector('[data-finder-tab="manual"]').click();
          const panel = document.querySelector('#manualPanel .vehicle-entry');
          panel.open = true;
          for (const name of ['make','model','year']) panel.querySelector('[data-entry="'+name+'"]').value = car[name] || '';
          const body = panel.querySelector('[data-entry="body"]');
          const reported = String(car['body-style'] || '').trim();
          let bodyValue = '';
          if (['utility', 'ute / pickup', 'ute'].includes((reported || '').toLowerCase())) bodyValue = 'Ute';
          else if ([...body.options].some(opt => opt.value.toLowerCase() === (reported || '').toLowerCase())) bodyValue = [...body.options].find(opt => opt.value.toLowerCase() === reported.toLowerCase()).value;
          else body.value = '';
          if (bodyValue) body.value = bodyValue;
          const engineText = car.engine || '';
          if (id !== sequence) return;
          if (data.reportId && data.vehicles.length === 1) window.shopRememberReport?.(data.reportId);
          const result = window.resolveShopVehicle({ make: car.make, model: car.model, year: String(car.year || ''), body: bodyValue, engine: engineText, variant: car.variant, provider: true });
          if (!result.ok || !result.matched) {
            window.shopForgetReport?.();
            window.applyPaywall?.();
          }
          const message = !result.ok
            ? 'That lookup did not include a make, model and four-digit year we can use.'
            : window.shopMatchMessage(result);
          panel.querySelector('.entry-status').textContent = message;
          status.textContent = message;
        };
        status.append(select);
      }
    } catch (error) {
      if (id === sequence) status.textContent = controller.signal.aborted
        ? 'Lookup timed out. Retry or enter the vehicle manually.'
        : 'Unable to load vehicle details. Check your connection or use manual entry.';
    } finally {
      clearTimeout(timer);
      if (id === sequence) button.disabled = false;
    }
  };
})();
