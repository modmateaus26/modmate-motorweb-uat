/* ShopTheBuild car shows and meets calendar. Data lives in events-data.js. */
(function eventsCalendar(){
  const data = window.SHOPTHEBUILD_EVENTS || {states: [], types: [], events: []};
  const states = Array.isArray(data.states) ? data.states : [];
  const types = Array.isArray(data.types) ? data.types : [];
  const listings = Array.isArray(data.events) ? data.events.filter(isCompleteListing) : [];
  const MAILTO = data.contactEmail || 'hello@shopthebuild.com.au';

  const stateFilters = document.getElementById('eventStateFilters');
  const typeFilters = document.getElementById('eventTypeFilters');
  const listingRoot = document.getElementById('eventListings');
  const launchRoot = document.getElementById('eventLaunchCards');
  const emptyEl = document.getElementById('eventEmpty');
  const statusEl = document.getElementById('eventFilterStatus');
  const form = document.getElementById('eventSubmitForm');
  const formStatus = document.getElementById('eventSubmitStatus');
  const copyBtn = document.getElementById('eventCopyTemplate');
  const mailtoLink = document.getElementById('eventMailtoLink');

  let selectedState = 'All';
  let selectedType = 'All';

  function isCompleteListing(event){
    return event && event.name && event.date && event.state && event.type;
  }

  function formatDate(iso){
    const parts = String(iso || '').split('-');
    if(parts.length !== 3) return iso || '';
    const date = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    if(Number.isNaN(date.getTime())) return iso;
    return date.toLocaleDateString('en-AU', {weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'});
  }

  function matches(event){
    const stateOk = selectedState === 'All' || event.state === selectedState;
    const typeOk = selectedType === 'All' || event.type === selectedType;
    return stateOk && typeOk;
  }

  function chip(label, value, group, pressed){
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'events-chip';
    button.textContent = label;
    button.setAttribute('data-filter-group', group);
    button.setAttribute('data-filter-value', value);
    button.setAttribute('aria-pressed', pressed ? 'true' : 'false');
    return button;
  }

  function renderFilters(){
    if(stateFilters){
      stateFilters.replaceChildren(chip('All', 'All', 'state', selectedState === 'All'));
      states.forEach(state => {
        stateFilters.appendChild(chip(state.code, state.code, 'state', selectedState === state.code));
      });
    }
    if(typeFilters){
      typeFilters.replaceChildren(chip('All', 'All', 'type', selectedType === 'All'));
      types.forEach(type => {
        typeFilters.appendChild(chip(type, type, 'type', selectedType === type));
      });
    }
  }

  function listingCard(event){
    const article = document.createElement('article');
    article.className = 'events-card' + (event.featured ? ' is-featured' : '');
    const kicker = document.createElement('p');
    kicker.className = 'eyebrow';
    kicker.textContent = [event.state, event.type, event.featured ? 'Featured Event Sponsor' : 'Community listing'].filter(Boolean).join(' · ');
    const title = document.createElement('h3');
    title.textContent = event.name;
    const meta = document.createElement('p');
    meta.className = 'events-card-meta';
    meta.textContent = [formatDate(event.date), event.suburb, event.venue].filter(Boolean).join(' · ');
    const organiser = document.createElement('p');
    organiser.textContent = event.organiser ? 'Listed by ' + event.organiser : '';
    article.append(kicker, title, meta);
    if(event.organiser) article.appendChild(organiser);
    if(event.url){
      const link = document.createElement('a');
      link.className = 'events-card-link';
      link.href = event.url;
      link.rel = 'noopener noreferrer';
      link.target = '_blank';
      link.textContent = 'Event details';
      article.appendChild(link);
    }
    return article;
  }

  function launchCard(state){
    const article = document.createElement('article');
    article.className = 'events-state-card';
    article.setAttribute('data-state-card', state.code);
    const kicker = document.createElement('p');
    kicker.className = 'eyebrow';
    kicker.textContent = state.code;
    const title = document.createElement('h3');
    title.textContent = 'Be first on the calendar';
    const copy = document.createElement('p');
    copy.textContent = 'No ' + state.name + ' shows or meets are listed yet. Clubs and organisers can list an upcoming event for free.';
    const action = document.createElement('a');
    action.href = '#submit-event';
    action.textContent = 'Submit a listing for ' + state.code;
    article.append(kicker, title, copy, action);
    return article;
  }

  function renderLaunchCards(){
    if(!launchRoot) return;
    launchRoot.replaceChildren();
    const visible = states.filter(state => selectedState === 'All' || state.code === selectedState);
    visible.forEach(state => launchRoot.appendChild(launchCard(state)));
    launchRoot.hidden = listings.length > 0 && listings.some(matches);
  }

  function renderListings(){
    if(!listingRoot) return;
    const matched = listings.filter(matches).sort((a, b) => {
      if(Boolean(a.featured) !== Boolean(b.featured)) return a.featured ? -1 : 1;
      return String(a.date).localeCompare(String(b.date));
    });
    listingRoot.replaceChildren();
    matched.forEach(event => listingRoot.appendChild(listingCard(event)));
    listingRoot.hidden = matched.length === 0;
    const directory = listingRoot.closest('.events-directory');
    if(directory) directory.hidden = listings.length === 0;
    if(emptyEl){
      emptyEl.hidden = matched.length !== 0 || listings.length === 0;
    }
    if(statusEl){
      if(!listings.length){
        statusEl.textContent = 'The calendar is open for free community listings. Filter by state or event type, then submit a show or meet.';
      }else if(!matched.length){
        statusEl.textContent = 'No listed shows or meets match those filters yet.';
      }else{
        statusEl.textContent = matched.length + (matched.length === 1 ? ' listing' : ' listings') + ' on the calendar.';
      }
    }
    renderLaunchCards();
  }

  function onFilterClick(event){
    const button = event.target.closest('button[data-filter-group]');
    if(!button) return;
    const group = button.getAttribute('data-filter-group');
    const value = button.getAttribute('data-filter-value');
    if(group === 'state') selectedState = value;
    if(group === 'type') selectedType = value;
    renderFilters();
    renderListings();
  }

  function fieldValue(id){
    const el = document.getElementById(id);
    return el ? String(el.value || '').trim() : '';
  }

  function listingChoice(){
    const checked = form ? form.querySelector('input[name="eventListing"]:checked') : null;
    return checked ? checked.value : 'Free community listing';
  }

  function submissionTemplate(){
    return [
      'CAR SHOW OR MEET LISTING',
      '',
      'Event name: ' + (fieldValue('eventName') || ''),
      'Date: ' + (fieldValue('eventDate') || ''),
      'State: ' + (fieldValue('eventState') || ''),
      'Suburb / venue: ' + (fieldValue('eventVenue') || ''),
      'Club / organiser: ' + (fieldValue('eventOrganiser') || ''),
      'Link: ' + (fieldValue('eventLink') || ''),
      'Listing: ' + listingChoice(),
      '',
      'Please review these details before sending.'
    ].join('\n');
  }

  function mailtoHref(){
    const name = fieldValue('eventName') || 'Car show or meet';
    const subject = 'ShopTheBuild event listing — ' + name;
    return 'mailto:' + MAILTO + '?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(submissionTemplate());
  }

  function refreshMailto(){
    if(mailtoLink) mailtoLink.setAttribute('href', mailtoHref());
  }

  async function copyTemplate(){
    const text = submissionTemplate();
    try{
      if(navigator.clipboard && navigator.clipboard.writeText){
        await navigator.clipboard.writeText(text);
        return true;
      }
    }catch(error){}
    const area = document.createElement('textarea');
    area.value = text;
    area.setAttribute('readonly', '');
    area.style.position = 'fixed';
    area.style.left = '-9999px';
    document.body.appendChild(area);
    area.select();
    let copied = false;
    try{ copied = document.execCommand('copy'); }catch(error){ copied = false; }
    area.remove();
    return copied;
  }

  function setFormStatus(text, isError){
    if(!formStatus) return;
    formStatus.textContent = text;
    formStatus.classList.toggle('is-error', !!isError);
    formStatus.classList.toggle('is-success', !isError && !!text);
  }

  if(stateFilters) stateFilters.addEventListener('click', onFilterClick);
  if(typeFilters) typeFilters.addEventListener('click', onFilterClick);

  renderFilters();
  renderListings();
  refreshMailto();

  if(form){
    form.addEventListener('input', refreshMailto);
    form.addEventListener('change', refreshMailto);
    form.addEventListener('submit', async (event) => {
      event.preventDefault();
      if(!form.reportValidity()) return;
      refreshMailto();
      const copied = await copyTemplate();
      window.location.href = mailtoHref();
      setFormStatus(copied
        ? 'The listing template is copied, and your email app should open a message to hello@shopthebuild.com.au. Review it, then press Send.'
        : 'Your email app should open a message to hello@shopthebuild.com.au. If it does not, copy the template or email that address.');
    });
  }

  if(copyBtn){
    copyBtn.addEventListener('click', async () => {
      const copied = await copyTemplate();
      setFormStatus(copied
        ? 'Listing template copied. Paste it into an email to hello@shopthebuild.com.au.'
        : 'Copy failed. Email hello@shopthebuild.com.au with the event name, date, state, suburb or venue, club or organiser, link, and free or featured listing.');
    });
  }
})();
