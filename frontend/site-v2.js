/* ShopTheBuild: mobile menu, approved workshop directory and business intake. */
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

  const mq = window.matchMedia(document.body.classList.contains('command-deck-page') ? '(max-width: 1360px)' : '(max-width: 1024px)');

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

  // workshops.json is an operator-curated, opt-in public dataset. Intake records
  // must never be published directly. Paid fields need an explicit approved tier.
  function tier(w){
    if(w.approved !== true) return 'basic';
    return ['featured','premium'].includes(w.tier) ? w.tier : 'basic';
  }
  const rank={premium:2,featured:1,basic:0};
  function safeUrl(value, image=false){
    if(typeof value!=='string'||!value.trim())return null;
    try{
      const u=new URL(value,location.href);
      if(!['https:','http:'].includes(u.protocol)||u.username||u.password)return null;
      if(image && (u.origin!==location.origin || !u.pathname.startsWith('/photos/')))return null;
      return u.href;
    }catch(e){return null;}
  }
  function addAction(container,label,href){
    if(!href)return;
    const a=document.createElement('a');a.textContent=label;a.href=href;
    if(href.startsWith('http')){a.target='_blank';a.rel='noopener noreferrer';}
    container.appendChild(a);
  }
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
    }).sort((a,b)=>rank[tier(b)]-rank[tier(a)]);
    results.replaceChildren();
    matched.forEach(w => {
      const li = document.createElement('li');
      li.className = 'directory-card';
      const loc = [w.suburb, w.state, w.postcode].filter(Boolean).join(' ');
      li.innerHTML = `<h3></h3><p class="directory-meta"></p><p class="directory-summary"></p>`;
      li.querySelector('h3').textContent = w.name || 'Workshop';
      li.querySelector('.directory-meta').textContent = [loc, w.specialty].filter(Boolean).join(' · ');
      li.querySelector('.directory-summary').textContent = w.summary || '';
      const level=tier(w);
      if(level!=='basic'){
        const badge=document.createElement('p');badge.className='directory-paid';
        badge.textContent=(level==='premium'?'Premium Workshop':'Featured Workshop')+' · Paid placement';li.appendChild(badge);
        const actions=document.createElement('div');actions.className='directory-actions';
        const phone=typeof w.phone==='string' ? w.phone.trim() : '';
        if(/^[+0-9 ()-]{7,24}$/.test(phone))addAction(actions,'Call '+phone,'tel:'+phone.replace(/[^+0-9]/g,''));
        addAction(actions,'Website',safeUrl(w.website));
        addAction(actions,'Book an appointment',safeUrl(w.booking));
        if(actions.children.length)li.appendChild(actions);
        if(level==='premium'){
          const logo=safeUrl(w.logo,true);
          if(logo){const img=document.createElement('img');img.className='directory-logo';img.src=logo;img.alt=(w.name||'Workshop')+' logo';img.loading='lazy';li.appendChild(img);}
          if(typeof w.description==='string' && w.description.trim()){
            const p=document.createElement('p');p.textContent=w.description;li.appendChild(p);
          }
          const photos=document.createElement('div');photos.className='directory-photos';
          for(const raw of (Array.isArray(w.photos)?w.photos:[]).slice(0,4)){
            const src=safeUrl(raw,true);if(!src)continue;
            const img=document.createElement('img');img.src=src;img.alt=(w.name||'Workshop')+' photo';img.loading='lazy';photos.appendChild(img);
          }
          if(photos.children.length)li.appendChild(photos);
        }
      }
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
    workshops = ['live','sample'].includes(data.status) && Array.isArray(data.workshops) ? data.workshops.filter(w=>w && typeof w==='object' && w.approved!==false && !['pending','rejected','unapproved','suspended'].includes(String(w.status||'').toLowerCase())) : [];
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

const INTAKE_ENDPOINT = String(window.STB_BUSINESS_INTAKE_ENDPOINT || '').trim();
const PLAN_LABELS = Object.freeze({
  basic: 'Basic — Free',
  featured_founding: 'Founding Featured — A$49/month for six months, then A$79/month; subject to approval',
  featured: 'Featured — A$79/month',
  premium: 'Premium — A$149/month'
});
const ENQUIRY_TYPES = Object.freeze({
  general: 'General enquiry', driver: 'Driver', workshop: 'Workshop listing', supplier: 'Parts supplier partnership',
  catalogue: 'Product catalogue integration', advertising: 'Advertising and sponsorship',
  business: 'General business enquiry', support: 'Customer support'
});
function requestId(){
  if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
  if (!window.crypto || !crypto.getRandomValues) throw new Error('Secure browser required');
  return Array.from(crypto.getRandomValues(new Uint8Array(24)), x=>x.toString(16).padStart(2,'0')).join('');
}
function intakeForm({form, button, emailButton, statusEl, modeEl, prepare, validate, honeypot}){
  let sending = false, previous = '', id = '';
  const enabled = !!INTAKE_ENDPOINT;
  function controls(){
    button.disabled = sending || !enabled;
    emailButton.disabled = sending;
    form.setAttribute('aria-busy', sending ? 'true' : 'false');
    for(const control of form.querySelectorAll('input, select, textarea')) control.disabled=sending;
  }
  if(!enabled && modeEl) modeEl.textContent = 'Online submissions are not connected yet. Prepare an email with your details, then review and send it from your email app.';
  controls();
  function ready(){
    if(!validate()) return false;
    if(honeypot && honeypot.value){
      setStatus(statusEl,'error','The form could not pass the spam check. Reload the page or use the business email address.');
      return false;
    }
    return true;
  }
  emailButton.addEventListener('click', ()=>{
    if(sending || !ready()) return;
    const {subject,body} = prepare();
    openMailto(subject,body);
    setStatus(statusEl, null, 'Email draft opened if your email app is configured. Nothing has been sent by this website. Review and press Send in your email app; your details are still here.');
  });
  form.addEventListener('submit', async e=>{
    e.preventDefault();
    if(sending || !ready()) return;
    if(!enabled){
      setStatus(statusEl,'error','Online submissions are unavailable. Use Prepare email instead.');
      return;
    }
    const {payload} = prepare();
    const fingerprint = JSON.stringify(payload);
    sending = true;
    controls();
    setStatus(statusEl,null,'Submitting securely…');
    try{
      if(fingerprint !== previous || !id){id=requestId();previous=fingerprint;}
      const response = await fetch(INTAKE_ENDPOINT, {
        method:'POST', headers:{'Content-Type':'application/json','Accept':'application/json'},
        credentials:'omit',body:JSON.stringify({...payload,request_id:id,honeypot:honeypot?.value||''}),
        signal: typeof AbortSignal !== 'undefined' && AbortSignal.timeout ? AbortSignal.timeout(15000) : undefined
      });
      const receipt=await response.json().catch(()=>null);
      if(!response.ok || !receipt || receipt.accepted!==true || !/^STB-[A-F0-9]{24}$/.test(receipt.reference||'')){
        throw new Error('No confirmed receipt');
      }
      form.reset();previous='';id='';
      setStatus(statusEl,'success','Received by ShopTheBuild. Your reference is '+receipt.reference+'. Keep this for follow-up. No payment has been taken.');
    }catch(err){
      setStatus(statusEl,'error','We could not confirm receipt. Your details have been retained. Retry or prepare an email instead.');
    }finally{
      sending=false;controls();
    }
  });
}

(function contactForm(){
  const form = document.getElementById('contactForm');
  if(!form) return;
  const nameInput = document.getElementById('contactName');
  const emailInput = document.getElementById('contactEmail');
  const typeInput = document.getElementById('contactType');
  const messageInput = document.getElementById('contactMessage');
  const statusEl = document.getElementById('contactStatus');
  const initialType = new URLSearchParams(location.search).get('type');
  if(Object.hasOwn(ENQUIRY_TYPES, initialType||'')) typeInput.value=initialType;
  function typeHint(){
    const hints={
      supplier:'Include your business name, website, brands or product ranges, Australian pricing/stock, and whether catalogue data and images may be used with your permission.',
      catalogue:'Include your catalogue format or feed, part numbers, Australian fitment evidence, price/stock update process and data/image permissions. Do not include login credentials.',
      advertising:'Include your business name, website, campaign or sponsorship idea, audience, and preferred timeframe.'
    };
    const hint=document.getElementById('contactTypeHint');
    if(hint)hint.textContent=hints[typeInput.value]||'';
  }
  typeInput.addEventListener('change',typeHint);form.addEventListener('reset',()=>window.setTimeout(typeHint,0));typeHint();
  function validate(){
    let ok = true;
    const messages=[
      [nameInput,'contactNameError',!nameInput.value.trim() ? 'Please enter your name.' : nameInput.value.trim().length>80 ? 'Please use 80 characters or fewer.' : ''],
      [emailInput,'contactEmailError',!isValidEmail(emailInput.value.trim()) || emailInput.value.trim().length>120 ? 'Please enter a valid email address.' : ''],
      [messageInput,'contactMessageError',!messageInput.value.trim() ? 'Please enter a message.' : messageInput.value.trim().length>2000 ? 'Please use 2000 characters or fewer.' : '']
    ];
    for(const [input,errorId,message] of messages){
      setFieldError(input,document.getElementById(errorId),message);
      if(message) ok=false;
    }
    if(!ok){
      setStatus(statusEl,'error','Please fix the highlighted fields and try again.');
      form.querySelector('[aria-invalid="true"]')?.focus();
    }
    return ok;
  }
  function prepare(){
    const name=nameInput.value.trim(), email=emailInput.value.trim(), message=messageInput.value.trim();
    const enquiryType=Object.hasOwn(ENQUIRY_TYPES,typeInput.value) ? typeInput.value : 'general';
    const label=ENQUIRY_TYPES[enquiryType];
    return {
      payload:{source:'contact', name, email, enquiry_type:enquiryType,message},
      subject:'ShopTheBuild enquiry ('+label+')',
      body:'CONTACT FORM\n\nName: '+name+'\nEmail: '+email+'\nEnquiry type: '+label+'\n\nMessage:\n'+message
    };
  }
  intakeForm({form,button:document.getElementById('contactSubmit'),emailButton:document.getElementById('contactEmailDraft'),
    modeEl:document.getElementById('contactMode'),statusEl,prepare,validate,honeypot:document.getElementById('contactCompany')});
})();
(function workshopApplication(){
  const form = document.getElementById('workshopApplication');
  if(!form) return;
  const statusEl=document.getElementById('applicationStatus');
  const field=id=>document.getElementById(id);
  document.querySelectorAll('.choose-plan').forEach(btn=>{
    btn.addEventListener('click',()=>{
      if(!Object.hasOwn(PLAN_LABELS,btn.dataset.plan))return;
      field('listingPlan').value=btn.dataset.plan;
      form.scrollIntoView({behavior:'smooth',block:'center'});
      field('listingBusiness').focus();
    });
  });
  function validate(){
    if(!form.reportValidity() || !field('listingConfirm').checked)return false;
    if(!Object.hasOwn(PLAN_LABELS,field('listingPlan').value)){
      setStatus(statusEl,'error','Please select a listing plan.');return false;
    }
    for(const id of ['listingBusiness','listingContact','listingEmail','listingPhone','listingLocation','listingDetails']){
      if(!field(id).value.trim()){
        field(id).focus();setStatus(statusEl,'error','Please complete all required fields.');return false;
      }
    }
    if(!isValidEmail(field('listingEmail').value.trim())){
      field('listingEmail').focus();setStatus(statusEl,'error','Please enter a valid email.');return false;
    }
    return true;
  }
  function prepare(){
    const values={
      plan:field('listingPlan').value,business:field('listingBusiness').value.trim(),
      contact:field('listingContact').value.trim(),email:field('listingEmail').value.trim(),phone:field('listingPhone').value.trim(),
      location:field('listingLocation').value.trim(),website:field('listingWebsite').value.trim(),
      specialty:field('listingSpecialty').value,details:field('listingDetails').value.trim(),
      confirmation:field('listingConfirm').checked
    };
    const body='WORKSHOP LISTING APPLICATION\n\nPreferred plan: '+PLAN_LABELS[values.plan]+
      '\nWorkshop: '+values.business+'\nContact: '+values.contact+'\nEmail: '+values.email+'\nPhone: '+values.phone+
      '\nLocation: '+values.location+'\nWebsite/social: '+(values.website||'Not supplied')+'\nSpecialty: '+values.specialty+
      '\n\nVehicles and services:\n'+values.details+'\n\nI confirm these details are accurate and I am authorised to submit this workshop.';
    return {payload:{source:'workshop',...values},subject:'ShopTheBuild workshop application',body};
  }
  intakeForm({form,button:field('applicationSubmit'),emailButton:field('applicationEmail'),statusEl,modeEl:field('applicationMode'),
    prepare,validate,honeypot:field('listingHoneypot')});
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
  else if(document.querySelector('[data-panel="motorbike"]') && !document.querySelector('[data-panel="car"]')) show('motorbike');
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

