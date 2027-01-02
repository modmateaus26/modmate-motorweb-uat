/* Homepage events teaser. Dates are compared in Australia/Sydney. */
(function homepageEvents(){
  const root = document.getElementById('eventsUpcoming');
  if(!root) return;
  const data = window.SHOPTHEBUILD_EVENTS || {events: []};
  const listings = Array.isArray(data.events) ? data.events.filter(isCompleteListing) : [];

  function isCompleteListing(event){
    return event && event.name && event.date && event.state && event.type;
  }

  function sydneyToday(){
    return new Date().toLocaleDateString('en-CA', {timeZone: 'Australia/Sydney'});
  }

  function formatDate(iso){
    const parts = String(iso || '').split('-');
    if(parts.length !== 3) return iso || '';
    const date = new Date(Number(parts[0]), Number(parts[1]) - 1, Number(parts[2]));
    if(Number.isNaN(date.getTime())) return iso;
    return date.toLocaleDateString('en-AU', {weekday: 'short', day: 'numeric', month: 'short', year: 'numeric'});
  }

  const today = sydneyToday();
  const upcoming = listings
    .filter(event => String(event.date) >= today)
    .sort((a, b) => String(a.date).localeCompare(String(b.date)))
    .slice(0, 4);

  root.replaceChildren();
  if(!upcoming.length){
    const empty = document.createElement('p');
    empty.textContent = 'No upcoming shows or meets are listed yet. Open the calendar to submit one.';
    root.appendChild(empty);
    return;
  }
  upcoming.forEach(event => {
    const link = document.createElement('a');
    link.href = 'events.html';
    const kicker = document.createElement('span');
    kicker.textContent = [event.state, event.type].filter(Boolean).join(' · ');
    const title = document.createElement('strong');
    title.textContent = event.name;
    const meta = document.createElement('small');
    meta.textContent = [formatDate(event.date), event.suburb, event.venue].filter(Boolean).join(' · ');
    link.append(kicker, title, meta);
    root.appendChild(link);
  });
})();
