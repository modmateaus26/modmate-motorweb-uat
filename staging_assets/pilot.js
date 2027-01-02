'use strict';
const el = id => document.getElementById(id);
const money = cents => 'A$' + (cents / 100).toFixed(2);
const vehicle = () => ({state:'VIC', plate:el('plate').value});
const statusText = message => {el('message').textContent = message;};
async function api(path, payload) {
  const res = await fetch('/api/build/'+path, {cache:'no-store', signal:AbortSignal.timeout(45000),
    ...(payload ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)} : {})});
  if (res.status === 401 && path !== 'session') {
    location.replace('/');
    throw new Error('Session expired. Sign in to restore your purchases.');
  }
  if (!(res.headers.get('content-type') || '').includes('application/json'))
    throw new Error('The service is unavailable. Reload My Garage before retrying.');
  const data = await res.json();
  if (!res.ok) throw new Error(data.error);
  return data;
}
function card(container, title, details) {
  const article = document.createElement('article');
  const h = document.createElement('strong');
  h.textContent = title;
  article.append(h, document.createElement('br'), details);
  el(container).append(article);
}
async function refresh() {
  const info = await api('lookup',{vehicle:vehicle()});
  const garage = await api('garage');
  el('vehicle').textContent = '2015 Toyota 86 '+info.identity.variant+' · FA20D · '+info.part+' · '+money(info.cents)+' parts';
  el('offers').hidden = !!info.access;
  el('generate').hidden = !info.access;
  el('generate').textContent = (info.access === 'unlimited' ? 'Unlimited' : 'One report available')+' · Generate at no extra charge';
  for (const id of ['single','unlimited']) el(id).disabled = false;
  el('history').textContent = garage.purchases.length ? '' : 'No pilot purchases yet.';
  for (const p of garage.purchases) card('history',p.plate+' VIC · '+money(p.cents),
    (p.offer === 'unlimited' ? 'Unlimited · no expiry' : p.used ? 'Single · used' : 'Single · available')+
    (p.created ? ' · '+new Date(p.created*1000).toLocaleDateString('en-AU') : ''));
  el('reports').textContent = garage.builds.length ? '' : 'No reports yet.';
  for (const {plate,report:r} of garage.builds) {
    if (!['PILOTGT','PILOTGTS'].includes(plate) || !r.parts?.length) continue;
    card('reports',plate+' VIC · '+money(r.parts_total_cents)+' parts',
      r.parts.map(p=>p.name+' · '+p.part_number).join(', ')+' — '+r.notice);
  }
}
async function run(action) {
  el('plate').disabled = true;
  el('generate').disabled = true;
  el('single').disabled = el('unlimited').disabled = true;
  statusText('Checking your account…');
  try {
    const message = await action();
    await refresh();
    statusText(message || '');
  } catch(e) {
    statusText(e.name === 'TimeoutError' ? 'Timed out. Reload My Garage before retrying.' : e.message);
    if (el('generate').hidden && el('offers').hidden) {
      el('vehicle').textContent = 'Could not load this registration. Reload to retry.';
    }
    el('single').disabled = el('unlimited').disabled = !el('auth').hidden;
  } finally {
    el('plate').disabled = el('generate').disabled = false;
  }
}
for (const id of ['generate','single','unlimited']) el(id).onclick = () => run(async()=>{
  const body = {vehicle:vehicle(),mode:el('mode').value,budget_cents:Math.round(Number(el('budget').value)*100)};
  if (id === 'generate') {
    statusText('Generating your report…');
    await api('report',body);
    return 'Report saved in My Garage.';
  }
  const result = await api('checkout',{...body,offer:id});
  if (result.pending) return 'Resume your pending '+result.pending+' checkout before changing plans.';
  if (result.expired) return 'Previous checkout expired. Choose your offer again.';
  if (result.access) return 'Your existing purchase is available.';
  const url = new URL(result.checkout_url);
  if (url.origin !== 'https://checkout.stripe.com') throw new Error('Invalid test checkout.');
  location.assign(url);
  return 'Opening Stripe sandbox…';
});
el('plate').onchange = () => {
  styleCar();
  if (el('auth').hidden) {
    el('vehicle').textContent = 'Looking up the selected registration…';
    el('generate').hidden = el('offers').hidden = true;
    run(async()=>{});
  }
};
window.addEventListener('pageshow', e => { if (e.persisted) location.reload(); });
async function boot() {
  if (!(await api('session')).account) {
    el('single').disabled = el('unlimited').disabled = true;
    return;
  }
  el('auth').hidden = true;
  el('logout').hidden = false;
  const q = new URLSearchParams(location.search);
  if (q.has('cancelled') && ['PILOTGT','PILOTGTS'].includes(q.get('pilot'))) {
    el('plate').value = q.get('pilot');
    styleCar();
  }
  await run(async()=>{
    if (q.has('session_id')) {
      const result = await api('checkout/verify',{session_id:q.get('session_id')});
      history.replaceState(null,'','/');
      el('plate').value = result.plate;
      styleCar();
      return 'Verified '+result.offer+' purchase · '+money(result.cents)+' once.';
    }
    return q.has('cancelled') ? 'Checkout cancelled. Select the same offer to resume.' : '';
  });
}
const root = el('visualGarage');
const ns = 'http://www.w3.org/2000/svg';
const stockSVG = root.querySelector('svg').innerHTML;
root.querySelector('button').addEventListener('click', () => {
  if (root.classList.contains('vg-stock')) root.querySelector('svg').innerHTML = stockSVG;
  else styleCar();
});
function styleCar() {
  updateVisualGarage([{n:'Vehicle wrap'}], '2015 Toyota 86 '+vehicle().plate.slice(5), 'Coupe');
  root.querySelector('output').textContent = 'Illustrative styling';
  for (const [key,id,unit] of [['paint','colour',''],['rim','rim',''],['pipe','pipe','px'],['drop','stance','px']])
    root.style.setProperty('--'+key,el(id).value+unit);
  root.querySelector('.vg-paint').style.opacity = el('finish').selectedIndex ? '.8' : '1';
  for (const wheel of root.querySelectorAll('.vg-tyre')) {
    const group = wheel.parentNode;
    const count = Number(el('spokes').value);
    const template = group.querySelector('path[transform]');
    group.querySelectorAll('path[transform]').forEach(p=>p.remove());
    const scale = Number(el('diam').value)/17;
    group.querySelector('circle[r="26"]').setAttribute('transform','scale('+scale+')');
    for(let i=0;i<count;i++) {
      const spoke = template.cloneNode();
      spoke.setAttribute('class','rim');
      spoke.setAttribute('transform','rotate('+360*i/count+') scale('+scale+')');
      group.insertBefore(spoke,group.lastElementChild);
    }
  }
  root.querySelector('.kit')?.remove();
  const kit = document.createElementNS(ns,'path');
  kit.setAttribute('class','kit');
  kit.setAttribute('d',['','M193 168H407','M193 168H407 M57 93V75H38H109'][el('kit').selectedIndex]);
  root.querySelector('.vg-shell').append(kit);
}
root.querySelectorAll('select,input[type=color]').forEach(control=>control.oninput=styleCar);
let photo;
el('remove').onclick = () => {
  if (photo) URL.revokeObjectURL(photo);
  el('reference').removeAttribute('src');
  el('reference').hidden = el('remove').hidden = true;
  el('photo').value = '';
};
el('photo').onchange = () => {
  const file = el('photo').files[0];
  el('remove').click();
  if (!file || !['image/jpeg','image/png','image/webp'].includes(file.type) || file.size>5000000)
    return statusText('Choose a JPEG, PNG or WebP under 5 MB.');
  photo = URL.createObjectURL(file);
  el('reference').src = photo;
  el('reference').hidden = el('remove').hidden = false;
};
styleCar();
boot().catch(()=>statusText('Unable to check sign-in. Reload to retry.'));
fetch('/workshops.json').then(r=>r.json()).then(({workshops})=>{
  const input=el('locationFilter');
  input.oninput=()=>{
    const terms=input.value.toLowerCase().trim().split(/\s+/);
    el('matches').replaceChildren();
    for(const w of workshops) {
      const tokens=[w.suburb,w.state,w.postcode,w.specialty,w.name].join(' ').toLowerCase().split(/\s+/);
      if (terms.every(t=>tokens.some(word=>word.startsWith(t)))) card('matches',w.name,w.suburb+' '+w.state+' '+w.postcode+' · '+w.specialty);
    }
    if (!el('matches').childElementCount) el('matches').textContent='No matching workshops. Try a wider area.';
  };
  input.oninput();
}).catch(()=>{el('matches').textContent='Workshop directory unavailable.';});
