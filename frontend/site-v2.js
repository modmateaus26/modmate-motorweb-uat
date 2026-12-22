/* ShopTheBuild: mobile menu, workshop directory, contact + workshop apply submit.
   Do not point FORM_ENDPOINT at a live service until Shannon confirms. */

const FORM_ENDPOINT = '';
const FORM_MAILTO = 'hello@shopthebuild.com.au';

(function analytics(){
  const id = String(window.STB_GA4_ID || '').trim();
  if (!/^G-[A-Z0-9]+$/.test(id)) return;
  const script = document.createElement('script');
  script.async = true;
  script.src = 'https://www.googletagmanager.com/gtag/js?id=' + encodeURIComponent(id);
  document.head.appendChild(script);
  window.dataLayer = window.dataLayer || [];
  function gtag(){ window.dataLayer.push(arguments); }
  window.gtag = gtag;
  gtag('js', new Date());
  gtag('config', id, { anonymize_ip: true });
})();

// To preview fictional sample listings, change this to 'workshops.sample.json'.
// Never use the invitation list in melbourne_workshops.csv as live data.
const WORKSHOPS_DATA_URL = 'workshops.json';

(function mobileMenu(){
  const toggle = document.getElementById('menuToggle');
  const nav = document.getElementById('site-nav');
  if(!toggle || !nav) return;

  const mq = window.matchMedia('(max-width: 1180px)');

  function isOpen(){ return toggle.getAttribute('aria-expanded') === 'true'; }

  function setOpen(open){
    if(!mq.matches){
      toggle.setAttribute('aria-expanded','false');
      toggle.setAttribute('aria-label','Open menu');
      nav.classList.remove('is-open');
      document.body.classList.remove('menu-open');
      return;
    }
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    nav.classList.toggle('is-open', open);
    document.body.classList.toggle('menu-open', open);
    if(open){
      const first = nav.querySelector('a');
      if(first) first.focus();
    }else{
      toggle.focus();
    }
  }

  toggle.addEventListener('click', () => setOpen(!isOpen()));

  nav.querySelectorAll('a').forEach(link => {
    link.addEventListener('click', () => { if(mq.matches) setOpen(false); });
  });

  document.addEventListener('keydown', (e) => {
    if(!mq.matches || !isOpen()) return;
    if(e.key === 'Escape'){
      e.preventDefault();
      setOpen(false);
      return;
    }
    if(e.key !== 'Tab') return;
    const focusable = [toggle, ...nav.querySelectorAll('a')];
    const i = focusable.indexOf(document.activeElement);
    if(e.shiftKey){
      if(i <= 0){ e.preventDefault(); focusable[focusable.length-1].focus(); }
    }else if(i === focusable.length-1){
      e.preventDefault();
      focusable[0].focus();
    }
  });

  document.addEventListener('click', (e) => {
    if(!mq.matches || !isOpen()) return;
    if(!nav.contains(e.target) && e.target !== toggle && !toggle.contains(e.target)){
      setOpen(false);
    }
  });

  const onBreak = () => setOpen(false);
  if(mq.addEventListener) mq.addEventListener('change', onBreak);
  else mq.addListener(onBreak);
})();

(function workshopDirectory(){
  const root = document.getElementById('workshopDirectory');
  if(!root) return;

  const filters = document.getElementById('directoryFilters');
  const suburbInput = document.getElementById('directorySuburb');
  const specialtyInput = document.getElementById('directorySpecialty');
  const banner = document.getElementById('directoryBanner');
  const placeholder = document.getElementById('directoryPlaceholder');
  const results = document.getElementById('directoryResults');
  const empty = document.getElementById('directoryEmpty');

  let workshops = [];
  let mode = 'placeholder';

  function locationTerms(value) {
    return String(value || '').toLowerCase().split(/[\s,]+/).filter(Boolean);
  }

  function applyFilters(){
    if(mode === 'placeholder') return;
    const terms = locationTerms(suburbInput.value);
    const specialty = (specialtyInput.value || '').trim().toLowerCase();
    const matched = workshops.filter(w => {
      const location = locationTerms([w.suburb, w.state, w.postcode].join(' '));
      const specHay = (w.specialty || '').toLowerCase();
      const suburbOk = terms.every(term => location.some(word => word.startsWith(term)));
      const specOk = !specialty || specHay === specialty;
      return suburbOk && specOk;
    });
    results.replaceChildren();
    matched.forEach(w => {
      const li = document.createElement('li');
      li.className = 'directory-card';
      const loc = [w.suburb, w.state, w.postcode].filter(Boolean).join(' ');
      li.innerHTML = `<h3></h3><p class="directory-meta"></p><p class="directory-summary"></p>`;
      li.querySelector('h3').textContent = w.name || 'Workshop';
      li.querySelector('.directory-meta').textContent = [loc, w.specialty].filter(Boolean).join(' · ');
      li.querySelector('.directory-summary').textContent = w.summary || '';
      const map = document.createElement('a');
      map.href = 'https://www.google.com/maps/search/?api=1&query=' +
        encodeURIComponent([w.name, loc, 'Australia'].filter(Boolean).join(', '));
      map.textContent = 'Find on Google Maps';
      map.target = '_blank';
      map.rel = 'noopener noreferrer';
      li.appendChild(map);
      results.appendChild(li);
    });
    results.hidden = matched.length === 0;
    empty.hidden = matched.length !== 0;
    placeholder.hidden = true;
    filters.hidden = false;
  }

  function showPlaceholder(){
    mode = 'placeholder';
    placeholder.hidden = false;
    filters.hidden = true;
    results.hidden = true;
    empty.hidden = true;
    banner.hidden = true;
  }

  function showListings(data){
    workshops = ['live','sample'].includes(data.status) && Array.isArray(data.workshops) ? data.workshops : [];
    if(!workshops.length){ showPlaceholder(); return; }
    mode = data.status === 'sample' ? 'sample' : 'live';
    placeholder.hidden = true;
    filters.hidden = false;
    if(mode === 'sample'){
      banner.hidden = false;
      banner.textContent = 'Showing sample listings for demonstration — these are not real workshops.';
    }else{
      banner.hidden = true;
    }
    applyFilters();
  }

  fetch(WORKSHOPS_DATA_URL, { cache: 'no-store' })
    .then(r => { if(!r.ok) throw new Error('Directory data unavailable'); return r.json(); })
    .then(showListings)
    .catch(() => showPlaceholder());

  filters.addEventListener('submit', event => { event.preventDefault(); applyFilters(); });
  suburbInput.addEventListener('input', applyFilters);
  specialtyInput.addEventListener('change', applyFilters);
})();

function setFieldError(input, errorEl, message){
  if(!input) return;
  if(message){
    input.setAttribute('aria-invalid','true');
    if(errorEl){
      errorEl.hidden = false;
      errorEl.textContent = message;
      input.setAttribute('aria-describedby', errorEl.id);
    }
  }else{
    input.removeAttribute('aria-invalid');
    if(errorEl){
      errorEl.hidden = true;
      errorEl.textContent = '';
    }
  }
}

function isValidEmail(value){
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value);
}

function openMailto(subject, body){
  const url = `mailto:${FORM_MAILTO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
  const a = document.createElement('a');
  a.href = url;
  a.style.display = 'none';
  document.body.appendChild(a);
  a.click();
  a.remove();
}

function setStatus(el, type, text){
  if(!el) return;
  el.classList.remove('is-success','is-error');
  if(type) el.classList.add(type === 'success' ? 'is-success' : 'is-error');
  el.textContent = text;
}

async function submitPayload({ payload, subject, body, statusEl, honeypotFilled }){
  if(honeypotFilled){
    setStatus(statusEl, 'success', 'Thanks — your message has been prepared.');
    return { ok: true, skipped: true };
  }
  if(FORM_ENDPOINT){
    try{
      const response = await fetch(FORM_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(payload)
      });
      if(!response.ok) throw new Error('Request failed');
      setStatus(statusEl, 'success', 'Thanks — your message has been sent. We will reply by email.');
      return { ok: true };
    }catch(err){
      setStatus(statusEl, 'error', 'We could not send that just now. Please email hello@shopthebuild.com.au or try again.');
      return { ok: false };
    }
  }
  openMailto(subject, body);
  setStatus(statusEl, 'success', 'Your email app will open with the message. Review it, then press Send. If it does not open, email hello@shopthebuild.com.au.');
  return { ok: true, mailto: true };
}

(function contactForm(){
  const form = document.getElementById('contactForm');
  if(!form) return;
  const nameInput = document.getElementById('contactName');
  const emailInput = document.getElementById('contactEmail');
  const typeInput = document.getElementById('contactType');
  const messageInput = document.getElementById('contactMessage');
  const honey = document.getElementById('contactCompany');
  const statusEl = document.getElementById('contactStatus');
  const nameError = document.getElementById('contactNameError');
  const emailError = document.getElementById('contactEmailError');
  const messageError = document.getElementById('contactMessageError');

  function validate(){
    let ok = true;
    const name = nameInput.value.trim();
    const email = emailInput.value.trim();
    const message = messageInput.value.trim();
    if(!name){ setFieldError(nameInput, nameError, 'Please enter your name.'); ok = false; }
    else setFieldError(nameInput, nameError, '');
    if(!email){ setFieldError(emailInput, emailError, 'Please enter your email address.'); ok = false; }
    else if(!isValidEmail(email)){ setFieldError(emailInput, emailError, 'Please enter a valid email address.'); ok = false; }
    else setFieldError(emailInput, emailError, '');
    if(!message){ setFieldError(messageInput, messageError, 'Please enter a message.'); ok = false; }
    else setFieldError(messageInput, messageError, '');
    if(!ok) setStatus(statusEl, 'error', 'Please fix the highlighted fields and try again.');
    else setStatus(statusEl, '', '');
    return ok;
  }

  [nameInput, emailInput, messageInput].forEach(input => {
    input.addEventListener('input', () => {
      if(input.getAttribute('aria-invalid') === 'true') validate();
    });
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    if(!validate()){
      const first = form.querySelector('[aria-invalid="true"]');
      if(first) first.focus();
      return;
    }
    const name = nameInput.value.trim();
    const email = emailInput.value.trim();
    const enquiryType = typeInput.value;
    const message = messageInput.value.trim();
    const payload = { source: 'modmate-contact', name, email, enquiryType, message, sentAt: new Date().toISOString() };
    const typeLabel = enquiryType ? ` (${enquiryType})` : '';
    const subject = `ShopTheBuild enquiry${typeLabel} — ${name}`;
    const body = `CONTACT FORM\n\nName: ${name}\nEmail: ${email}\nEnquiry type: ${enquiryType || 'Not specified'}\n\nMessage:\n${message}\n`;
    const result = await submitPayload({
      payload, subject, body, statusEl,
      honeypotFilled: !!(honey && honey.value.trim())
    });
    if(result.ok) form.reset();
  });
})();

(function workshopApplication(){
  const form = document.getElementById('workshopApplication');
  if(!form) return;
  const statusEl = document.getElementById('applicationStatus');

  form.onsubmit = async (e) => {
    e.preventDefault();
    if(!form.reportValidity()) return;
    const values = {
      plan: document.getElementById('listingPlan').value,
      business: document.getElementById('listingBusiness').value.trim(),
      contact: document.getElementById('listingContact').value.trim(),
      email: document.getElementById('listingEmail').value.trim(),
      phone: document.getElementById('listingPhone').value.trim(),
      location: document.getElementById('listingLocation').value.trim(),
      website: document.getElementById('listingWebsite').value.trim() || 'Not supplied',
      specialty: document.getElementById('listingSpecialty').value,
      details: document.getElementById('listingDetails').value.trim()
    };
    const payload = { source: 'modmate-workshop-application', ...values, sentAt: new Date().toISOString() };
    const subject = `ShopTheBuild workshop application — ${values.business}`;
    const body = `WORKSHOP LISTING APPLICATION\n\nPreferred plan: ${values.plan}\nWorkshop: ${values.business}\nContact: ${values.contact}\nEmail: ${values.email}\nPhone: ${values.phone}\nLocation: ${values.location}\nWebsite/social: ${values.website}\nSpecialty: ${values.specialty}\n\nVehicles and services:\n${values.details}\n\nI confirm these details are accurate and I am authorised to submit this workshop.`;
    const result = await submitPayload({ payload, subject, body, statusEl, honeypotFilled: false });
    if(result.ok && !result.mailto) form.reset();
  };
})();

/* Motorbike / Car section switch. Contact and listing stay visible in both modes.
   Workshop directory lives in the car command deck, so #workshops opens that panel. */
(function vehicleSections(){
  const moto = {motorbike:1, chopper:1, 'harley-davidson':1, 'motorbike-performance':1, 'motorbike-builders':1, 'builder-autobahn':1, 'motorbike-workshops':1, 'motorbike-guides':1, 'motorbike-planner':1};
  const car = {car:1, finder:1, guides:1, results:1, 'car-catalogue':1, 'example-catalogues':1, holley:1, 'car-parts':1, 'car-performance':1, 'holley-customiser':1, 'car-shops':1, 'builder-supercheap-auto':1, 'builder-superspares':1, 'builder-automotive-superstore':1, top:1, workshops:1, 'shop-groups':1, 'report-banner':1};
  const nav = document.getElementById('site-nav');
  if(!document.querySelector('[data-panel]')) return;

  function show(section){
    document.documentElement.setAttribute('data-show', section);
    if(!nav) return;
    nav.querySelectorAll('[data-section]').forEach((link) => {
      link.classList.toggle('is-active', link.getAttribute('data-section') === section);
    });
  }

  function fromHash(){
    const id = (location.hash || '').replace('#', '');
    if(moto[id]) return 'motorbike';
    if(car[id]) return 'car';
    return null;
  }

  const initial = fromHash();
  if(initial) show(initial);
  else show(document.documentElement.getAttribute('data-show') || 'car');

  window.addEventListener('hashchange', () => {
    const next = fromHash();
    if(next) show(next);
  });
  if(nav){
    nav.querySelectorAll('[data-section]').forEach((link) => {
      link.addEventListener('click', () => show(link.getAttribute('data-section')));
    });
  }
})();

/* Direct hash loads wait until async catalogues finish, then scroll once.
   Later hash changes keep the browser's smooth scroll and only correct if layout moves. */
(function hashLanding(){
  const pending = window.__stbPendingHash || '';
  let directoryNeeded = false;
  let directoryDone = !!window.__stbDirectoryReady;
  let catalogsNeeded = 0;
  let catalogsDone = 0;
  let landed = !pending;
  let following = false;
  let followTimer = 0;
  let landTimer = 0;
  let aligning = false;
  let anchorTop = null;

  function hashValue(){
    const live = (location.hash || '').replace(/^#/, '');
    const raw = live || pending;
    if (!raw) return '';
    try { return decodeURIComponent(raw); }
    catch (error) { return raw; }
  }

  function targetEl(){
    const id = hashValue();
    return id ? document.getElementById(id) : null;
  }

  function deltaOf(el){
    const margin = parseFloat(getComputedStyle(el).scrollMarginTop) || 0;
    return el.getBoundingClientRect().top - margin;
  }

  function align(behavior){
    const el = targetEl();
    if (!el || !el.getClientRects().length || aligning) return false;
    if (Math.abs(deltaOf(el)) < 4) return true;
    aligning = true;
    const root = document.documentElement;
    const previous = root.style.scrollBehavior;
    const instant = behavior !== 'smooth';
    if (instant) root.style.scrollBehavior = 'auto';
    el.scrollIntoView({ block: 'start', behavior: instant ? 'auto' : 'smooth' });
    window.requestAnimationFrame(() => {
      if (instant) root.style.scrollBehavior = previous;
      aligning = false;
    });
    return true;
  }

  function restoreHash(){
    if (!pending || location.hash) return;
    try {
      history.replaceState(null, '', location.pathname + location.search + '#' + pending);
    } catch (error) {}
  }

  function armFollow(ms){
    following = true;
    window.clearTimeout(followTimer);
    followTimer = window.setTimeout(() => { following = false; }, ms);
  }

  function markAnchor(){
    const el = targetEl();
    anchorTop = el && el.getClientRects().length ? el.getBoundingClientRect().top + window.scrollY : null;
  }

  function correct(){
    if (!following || aligning) return;
    const el = targetEl();
    if (!el || !el.getClientRects().length) return;
    const top = el.getBoundingClientRect().top + window.scrollY;
    if (anchorTop == null) {
      anchorTop = top;
      return;
    }
    if (Math.abs(top - anchorTop) < 12) return;
    anchorTop = top;
    if (Math.abs(deltaOf(el)) > 8) align('auto');
  }

  function prerequisitesMet(){
    if (catalogsNeeded && catalogsDone < catalogsNeeded) return false;
    if (directoryNeeded && !directoryDone) return false;
    return true;
  }

  function tryLand(){
    if (!pending || landed) return;
    if (!prerequisitesMet()) return;
    window.clearTimeout(landTimer);
    landTimer = window.setTimeout(() => {
      if (!pending || landed || !prerequisitesMet()) return;
      landed = true;
      restoreHash();
      align('auto');
      markAnchor();
      armFollow(1800);
    }, 350);
  }

  function boot(){
    // Keep the deep link available even if the user reloads before layout settles.
    restoreHash();
    catalogsNeeded = document.querySelectorAll('[data-catalog-section]').length;
    directoryNeeded = !!document.getElementById('motorbikeDirectory');
    if (!pending) return;
    if (!catalogsNeeded && !directoryNeeded) {
      landed = true;
      restoreHash();
      align('auto');
      markAnchor();
      return;
    }
    tryLand();
    window.setTimeout(() => {
      if (landed || !pending) return;
      landed = true;
      restoreHash();
      align('auto');
      markAnchor();
      armFollow(1200);
    }, 4500);
  }

  window.addEventListener('stb-catalog-settled', () => {
    catalogsDone += 1;
    tryLand();
  });
  window.addEventListener('stb-motorbike-directory-ready', () => {
    directoryDone = true;
    tryLand();
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  window.addEventListener('hashchange', () => {
    landed = true;
    markAnchor();
    armFollow(8000);
    const startY = window.scrollY;
    window.setTimeout(() => {
      const el = targetEl();
      if (!following || !el || !el.getClientRects().length) return;
      if (Math.abs(window.scrollY - startY) < 2 && Math.abs(deltaOf(el)) > 20) {
        align('auto');
        markAnchor();
      }
    }, 140);
    function finish(){
      window.removeEventListener('scrollend', finish);
      const el = targetEl();
      if (!following || !el || !el.getClientRects().length) return;
      if (Math.abs(deltaOf(el)) > 8) {
        align('auto');
        markAnchor();
      }
    }
    window.addEventListener('scrollend', finish);
  });

  window.addEventListener('load', () => {
    if (pending && !landed) tryLand();
    else correct();
  });

  if (document.fonts && document.fonts.ready) {
    document.fonts.ready.then(() => {
      if (!hashValue()) return;
      if (!landed) {
        tryLand();
        return;
      }
      armFollow(600);
      correct();
    });
  }

  function watchLayout(){
    if (!window.ResizeObserver || !document.body) return;
    new ResizeObserver(() => {
      if (pending && !landed) {
        if (prerequisitesMet()) tryLand();
        return;
      }
      correct();
    }).observe(document.body);
  }
  if (document.body) watchLayout();
  else document.addEventListener('DOMContentLoaded', watchLayout);

(function newsletter(){
  const form = document.getElementById('newsletterForm');
  if(!form) return;
  const status = document.getElementById('newsletterStatus');
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    const email = (document.getElementById('newsletterEmail').value || '').trim();
    if(!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)){
      if(status) status.textContent = 'Enter an email address.';
      return;
    }
    const subject = 'ShopTheBuild newsletter';
    const body = `Please add this address to the ShopTheBuild newsletter:\n\n${email}\n`;
    window.location.href = `mailto:${FORM_MAILTO}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
    if(status) status.textContent = 'Your email app will open a message to hello@shopthebuild.com.au. Send it to join the list. There is no separate signup server.';
  });
})();

  function userTookOver(event){
    if (!following) return;
    if (event.type === 'keydown') {
      const scrollKeys = { ArrowDown: 1, ArrowUp: 1, PageDown: 1, PageUp: 1, Home: 1, End: 1, ' ': 1 };
      if (!scrollKeys[event.key]) return;
    }
    following = false;
  }
  window.addEventListener('wheel', userTookOver, { passive: true });
  window.addEventListener('touchmove', userTookOver, { passive: true });
  window.addEventListener('keydown', userTookOver);
})();
