/* ShopTheBuild Australian car shows and meets calendar.
   Edit this file to add or update listings. Leave events as an empty
   array until a club or organiser has submitted a real upcoming event.

   Each listing needs:
     name       Event name
     date       ISO date, YYYY-MM-DD
     state      VIC, NSW, QLD, WA, SA, TAS, ACT or NT
     suburb     Suburb
     venue      Venue name
     type       Car Show, Car Meet, Cruise Night or Track Day
     organiser  Club or organiser
     url        Public event page, or an empty string
     featured   true for a Featured Event Sponsor listing

   Do not add a listing until the date, place and organiser are confirmed.
   Featured listings appear first. Free community listings follow by date. */
window.SHOPTHEBUILD_EVENTS = {
  status: 'launching',
  contactEmail: 'hello@shopthebuild.com.au',
  contactPhone: '0411 125 773',
  states: [
    {code: 'VIC', name: 'Victoria'},
    {code: 'NSW', name: 'New South Wales'},
    {code: 'QLD', name: 'Queensland'},
    {code: 'WA', name: 'Western Australia'},
    {code: 'SA', name: 'South Australia'},
    {code: 'TAS', name: 'Tasmania'},
    {code: 'ACT', name: 'Australian Capital Territory'},
    {code: 'NT', name: 'Northern Territory'}
  ],
  types: ['Car Show', 'Car Meet', 'Cruise Night', 'Track Day'],
  events: []
};
