'use strict';
const byId = id => document.getElementById(id);
const message = text => { byId('status').textContent = text; };
function render(history) {
  byId('reports').replaceChildren();
  for (const item of history) {
    const card = document.createElement('article');
    const offer = item.offer === 'single' ? (item.access === 'used' ? 'Single used' : 'Single available') : 'Unlimited';
    const report = item.report;
    card.textContent = [item.state,item.plate,offer].join(' · ');
    function line(text) {
      const p = document.createElement('p');
      p.textContent = text;
      card.append(p);
    }
    if (item.reference) line('Order reference · '+item.reference);
    if (report) {
      const money = cents => 'A$'+(cents/100).toFixed(2);
      const v = report.identity;
      if (v) line([v.year,v.make,v.model,v.variant,v.body,v.engine,v.drivetrain,v.transmission].filter(Boolean).join(' '));
      if (report.goal) line('Goal · '+report.goal.replaceAll('_',' '));
      for (const part of report.parts) {
        line([part.manufacturer,part.name,part.part_number].filter(Boolean).join(' ')+
          (Number.isInteger(part.price_cents) ? ' · '+money(part.price_cents) : ''));
      }
      line('Parts total · '+money(report.parts_total_cents)+
        (report.budget_cents ? ' of '+money(report.budget_cents)+' budget' : ''));
      if (report.installation_notes) line(report.installation_notes);
      line(report.notice);
    }
    byId('reports').append(card);
  }
}
async function call(payload) {
  const response = await fetch('/api/builds', {cache:'no-store', signal:AbortSignal.timeout(45000),
    ...(payload ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)} : {})});
  if (response.status === 401) {
    render([]);
    byId('account').hidden = byId('logout').hidden = true;
    byId('login').hidden = false;
    throw Error('Sign in to see your account and saved builds.');
  }
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  return result;
}
async function run(data) {
  const buttons = document.querySelectorAll('#account button');
  buttons.forEach(b => { b.disabled = true; });
  message('Checking your account…');
  try {
    const result = await call(data);
    if (result.url) {
      const u = new URL(result.url);
      if (u.origin !== 'https://checkout.stripe.com') throw Error('Invalid checkout destination.');
      location.assign(u.href);
      return;
    }
    byId('login').hidden = true;
    byId('account').hidden = byId('logout').hidden = false;
    render(result.history || (await call()).history);
    message(result.more_pending ? 'More checkouts to check. Wait ten seconds, then select Recover purchases again.' :
      result.phase === 'expired' ? 'Checkout expired. Select an offer to try again.' :
      result.phase === 'pending' ? 'Payment pending. Resume the original offer or recover purchases.' :
      result.phase === 'paid' ? 'Already paid. Generate with existing access.' :
      data?.action === 'generate' ? 'Report saved.' : 'Signed in. Your saved builds appear below.');
  } catch (err) { message(err.message || 'Recover purchases before retrying.'); }
  finally {
    buttons.forEach(b => { b.disabled = false; });
    byId('status').scrollIntoView({block:'nearest'});
  }
}
byId('recover').onclick = () => run({action:'recover'});
byId('build')?.addEventListener('submit', e => {
  e.preventDefault();
  const fields = Object.fromEntries(new FormData(e.target));
  const offer = e.submitter.value;
  run({...fields,budget:Math.round(Number(fields.budget)*100),offer,
    action:offer === 'generate' ? 'generate' : 'checkout'});
});
window.addEventListener('pageshow',e => { if (e.persisted) location.reload(); });
const returned = new URLSearchParams(location.search).has('return');
history.replaceState(null,'','/builds');
run(returned ? {action:'recover'} : undefined);
