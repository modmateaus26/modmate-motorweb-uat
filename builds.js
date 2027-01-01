'use strict';
const byId = id => document.getElementById(id);
const CHECKOUT_FAIL = 'Checkout could not start and you have not been charged. Please try again shortly.';
const REQUEST_FAIL = 'The request could not be completed. Please try again shortly.';
const message = (text, isError) => {
  const status = byId('status');
  status.textContent = text;
  status.classList.toggle('error', !!isError);
};
function render(history) {
  byId('reports').replaceChildren();
  for (const item of history) {
    const card = document.createElement('article');
    const offer = item.offer === 'single' ? (item.access === 'used' ? 'Single used' : 'Single available') : 'Unlimited';
    const report = item.report;
    card.textContent = [item.state,item.plate,offer].join(' · ');
    if (report) {
      const p = document.createElement('p');
      if (report.guidance_mode) {
        const recs = (report.recommendations || []).map(x => x.title+': '+x.detail).join(' ');
        p.textContent = (report.summary ? report.summary+' ' : '') + recs +
          (recs || report.summary ? ' ' : '') + (report.notice || '');
      } else {
        p.textContent = report.parts.map(x => x.name+' '+x.part_number).join(', ')+
          ' · A$'+(report.parts_total_cents/100).toFixed(2)+' in parts. '+report.notice;
      }
      card.append(p);
    }
    byId('reports').append(card);
  }
}
async function call(payload) {
  const checkout = payload?.action === 'checkout';
  let response;
  try {
    response = await fetch('/api/builds', {cache:'no-store', signal:AbortSignal.timeout(45000),
      ...(payload ? {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)} : {})});
  } catch (err) {
    throw Error(checkout ? CHECKOUT_FAIL : REQUEST_FAIL);
  }
  if (response.status === 401) {
    render([]);
    byId('account').hidden = byId('logout').hidden = true;
    byId('login').hidden = false;
    throw Error('Sign in to see your account and saved builds.');
  }
  let result;
  try {
    result = await response.json();
  } catch (err) {
    throw Error(checkout ? CHECKOUT_FAIL : REQUEST_FAIL);
  }
  if (!response.ok) {
    if (checkout && response.status !== 400 && response.status !== 403 && response.status !== 429)
      throw Error(CHECKOUT_FAIL);
    throw Error(result.error || (checkout ? CHECKOUT_FAIL : REQUEST_FAIL));
  }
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
  } catch (err) {
    const checkout = data?.action === 'checkout';
    message(err.message || (checkout ? CHECKOUT_FAIL : REQUEST_FAIL), true);
  }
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
