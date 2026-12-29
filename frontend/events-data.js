/* ShopTheBuild Australian car shows and meets calendar.
   Edit this file to add or update listings.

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
  events: [
    {
      name: 'Colac Motorfest',
      date: '2027-01-16',
      state: 'VIC',
      suburb: 'Colac',
      venue: 'Colac Showgrounds',
      type: 'Car Show',
      organiser: 'Colac Motorfest',
      url: 'https://www.colacmotorfest.com.au/',
      featured: false
    },
    {
      name: 'Northern Car / Bike Show & Shine',
      date: '2027-01-17',
      state: 'VIC',
      suburb: 'Pascoe Vale',
      venue: 'Cole Reserve',
      type: 'Car Show',
      organiser: 'West Coburg St Andrews Cricket Club',
      url: 'https://www.aomc.asn.au/events/northern-car-bike-show-shine',
      featured: false
    },
    {
      name: 'Caffeine & Gasoline - January',
      date: '2027-01-17',
      state: 'VIC',
      suburb: 'North Geelong',
      venue: 'Federal Mills Precinct',
      type: 'Car Meet',
      organiser: 'Geelong Motoring Enthusiasts',
      url: 'https://www.aomc.asn.au/events/caffeine-gasoline-january',
      featured: false
    },
    {
      name: 'AOMC RACV Festival of Motoring',
      date: '2027-01-17',
      state: 'VIC',
      suburb: 'Langwarrin',
      venue: 'Cruden Farm',
      type: 'Car Show',
      organiser: 'Association of Motoring Clubs',
      url: 'https://www.aomc.asn.au/aomc-events/festival-of-motoring',
      featured: false
    },
    {
      name: 'Rob Roy Hillclimb Championship Round 1',
      date: '2027-01-17',
      state: 'VIC',
      suburb: 'Smiths Gully',
      venue: 'Rob Roy Hillclimb',
      type: 'Track Day',
      organiser: '',
      url: 'https://www.aomc.asn.au/events/rob-roy-hillclimb-championship-round-1',
      featured: false
    },
    {
      name: 'Classics on the Hill',
      date: '2027-01-24',
      state: 'VIC',
      suburb: 'Warrnambool',
      venue: 'Cannon Hill Reserve',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.aomc.asn.au/events/classics-on-the-hill',
      featured: false
    },
    {
      name: 'Caffeine & Gasoline - Australia Day',
      date: '2027-01-26',
      state: 'VIC',
      suburb: 'North Geelong',
      venue: 'Federal Mills Precinct',
      type: 'Car Meet',
      organiser: '',
      url: 'https://www.aomc.asn.au/events/caffeine-gasoline-australia-day',
      featured: false
    },
    {
      name: 'DVHCC Car & Bike Show',
      date: '2027-01-26',
      state: 'VIC',
      suburb: 'Keysborough',
      venue: 'Masonic Centre',
      type: 'Car Show',
      organiser: 'DVHCC',
      url: 'https://www.aomc.asn.au/events/dvhcc-car-bike-show',
      featured: false
    },
    {
      name: 'Australia Day Car Show & Swap Meet',
      date: '2027-01-26',
      state: 'VIC',
      suburb: 'Laverton North',
      venue: 'Laverton Market',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.aomc.asn.au/events/australia-day-car-show-swap-meet',
      featured: false
    },
    {
      name: 'Mercedes at MOVE',
      date: '2027-02-06',
      state: 'VIC',
      suburb: 'Kialla',
      venue: 'MOVE',
      type: 'Car Show',
      organiser: 'Mercedes-Benz Club (Victoria)',
      url: 'https://www.aomc.asn.au/events/mercedes-at-move',
      featured: false
    },
    {
      name: '40th Annual Picnic at Hanging Rock Car Show',
      date: '2027-02-14',
      state: 'VIC',
      suburb: 'Woodend',
      venue: 'Hanging Rock Reserve',
      type: 'Car Show',
      organiser: 'Macedon Ranges and District Motor Club',
      url: 'https://mradmc.com.au/',
      featured: false
    },
    {
      name: 'AOMC British & European Motoring Show',
      date: '2027-02-14',
      state: 'VIC',
      suburb: 'Yarra Glen',
      venue: 'Yarra Glen Racecourse',
      type: 'Car Show',
      organiser: 'Association of Motoring Clubs',
      url: 'https://www.aomc.asn.au/events/aomc-british-european-motoring-show',
      featured: false
    },
    {
      name: 'Gembrook Classic & Custom Car Show & Swap Meet',
      date: '2027-02-21',
      state: 'VIC',
      suburb: 'Gembrook',
      venue: 'Gembrook Recreation Reserve',
      type: 'Car Show',
      organiser: 'Rotary Club of Emerald & District',
      url: 'https://www.aomc.asn.au/events/gembrook-classic-custom-car-show-swap-meet-1',
      featured: false
    },
    {
      name: 'Caffeine & Gasoline - February',
      date: '2027-02-21',
      state: 'VIC',
      suburb: 'North Geelong',
      venue: 'Federal Mills Precinct',
      type: 'Car Meet',
      organiser: 'Geelong Motoring Enthusiasts',
      url: 'https://www.aomc.asn.au/events/caffeine-gasoline-february',
      featured: false
    },
    {
      name: 'Seymour\'s Annual Show n Shine',
      date: '2027-03-08',
      state: 'VIC',
      suburb: 'Seymour',
      venue: 'King\'s Park',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.aomc.asn.au/events/seymour-s-annual-show-n-shine',
      featured: false
    },
    {
      name: 'Phillip Island Festival of Motoring',
      date: '2027-03-12',
      state: 'VIC',
      suburb: 'Phillip Island',
      venue: 'Phillip Island',
      type: 'Car Show',
      organiser: 'Association of Motoring Clubs',
      url: 'https://www.aomc.asn.au/aomc-events/phillip-island-festival-of-motoring',
      featured: false
    },
    {
      name: 'Caffeine & Gasoline - March',
      date: '2027-03-21',
      state: 'VIC',
      suburb: 'North Geelong',
      venue: 'Federal Mills Precinct',
      type: 'Car Meet',
      organiser: 'Geelong Motoring Enthusiasts',
      url: 'https://www.aomc.asn.au/events/caffeine-gasoline-march',
      featured: false
    },
    {
      name: 'Unsung Heroes - The Cars of Our Lives',
      date: '2027-03-21',
      state: 'VIC',
      suburb: 'Heatherton',
      venue: 'Shannons Melbourne',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.aomc.asn.au/events/unsung-heroes-the-cars-of-our-lives',
      featured: false
    },
    {
      name: 'Nissan Datsun Nationals 2027',
      date: '2027-03-26',
      state: 'VIC',
      suburb: 'Benalla',
      venue: 'Winton Motor Raceway',
      type: 'Car Show',
      organiser: 'Nissan Datsun Nationals',
      url: 'https://www.nisdatnats.com.au/',
      featured: false
    },
    {
      name: 'AutoBrunch car display',
      date: '2027-01-03',
      state: 'NSW',
      suburb: 'St Ives',
      venue: 'St Ives Showground',
      type: 'Car Meet',
      organiser: 'North Shore Sporting Car Club',
      url: 'https://fiatclub.net.au/events.php',
      featured: false
    },
    {
      name: 'Motorsport Festival Celebrating the First Australian Grand Prix',
      date: '2027-01-15',
      state: 'NSW',
      suburb: 'Goulburn',
      venue: 'Goulburn Recreation Area',
      type: 'Car Show',
      organiser: 'Celebrate Goulburn Group',
      url: 'https://www.nsw.gov.au/visiting-and-exploring-nsw/nsw-events/motorsport-festival-celebrating-first-australian-grand-prix',
      featured: false
    },
    {
      name: 'Rouse Hill Cars & Coffee',
      date: '2027-01-16',
      state: 'NSW',
      suburb: 'Rouse Hill',
      venue: 'Supercheap Auto Rouse Hill',
      type: 'Car Meet',
      organiser: 'Classic Cars Coffee Rouse Hill',
      url: 'https://fiatclub.net.au/events.php',
      featured: false
    },
    {
      name: 'Kandos Street Machine and Hot Rod Show',
      date: '2027-01-23',
      state: 'NSW',
      suburb: 'Kandos',
      venue: 'Simpkins Park',
      type: 'Car Show',
      organiser: 'Rylstone Kandos Street Machine Club',
      url: 'https://www.midwestern.nsw.gov.au/Community/Events-directory/Kandos-Street-Machine-and-Hot-Rod-Show',
      featured: false
    },
    {
      name: 'Coffee & Park',
      date: '2027-01-31',
      state: 'NSW',
      suburb: 'Centennial Park',
      venue: 'The Spruce Goose Diner',
      type: 'Car Meet',
      organiser: 'The Fiat Club Australia',
      url: 'https://fiatclub.net.au/events.php',
      featured: false
    },
    {
      name: 'Gnoo Blas Classic 2027',
      date: '2027-02-05',
      state: 'NSW',
      suburb: 'Orange',
      venue: '31 Huntley Road',
      type: 'Car Show',
      organiser: 'Gnoo Blas Classic Car Club',
      url: 'https://www.nsw.gov.au/visiting-and-exploring-nsw/nsw-events/gnoo-blas-classic-2027',
      featured: false
    },
    {
      name: 'Meguiar\'s Bathurst 12 Hour 2027',
      date: '2027-02-12',
      state: 'NSW',
      suburb: 'Bathurst',
      venue: 'Mount Panorama',
      type: 'Track Day',
      organiser: 'Supercars',
      url: 'https://www.supercars.com/events/2027-meguiars-bathurst-12-hour',
      featured: false
    },
    {
      name: 'Spinout Rock n Roll Festival',
      date: '2027-02-19',
      state: 'NSW',
      suburb: 'Camden',
      venue: 'John & Argyle Street',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.nsw.gov.au/visiting-and-exploring-nsw/nsw-events/spinout-rock-n-roll-festival',
      featured: false
    },
    {
      name: 'North Coast Show n Shine',
      date: '2027-02-21',
      state: 'NSW',
      suburb: 'Ballina',
      venue: 'Ballina Jockey Club',
      type: 'Car Show',
      organiser: 'North Coast Show n Shine',
      url: 'https://www.northcoastshowandshine.com/',
      featured: false
    },
    {
      name: 'Sydney Harbour Concours d\'Elegance 2027',
      date: '2027-02-26',
      state: 'NSW',
      suburb: 'Cockatoo Island',
      venue: 'Cockatoo Island',
      type: 'Car Show',
      organiser: 'Sydney Harbour Concours d\'Elegance',
      url: 'https://www.sydneyharbourconcours.com.au/',
      featured: false
    },
    {
      name: 'Dunlop Sydney Super 440',
      date: '2027-02-26',
      state: 'NSW',
      suburb: 'Eastern Creek',
      venue: 'Sydney Motorsport Park',
      type: 'Track Day',
      organiser: 'Supercars',
      url: 'https://www.nsw.gov.au/visiting-and-exploring-nsw/nsw-events/dunlop-sydney-super-440',
      featured: false
    },
    {
      name: 'Powercruise #102 Sydney',
      date: '2027-03-04',
      state: 'NSW',
      suburb: 'Eastern Creek',
      venue: 'Sydney Motorsport Park',
      type: 'Car Show',
      organiser: 'Powercruise',
      url: 'https://www.powercruise.com/event/powercruise-102-sydney-march-2027/',
      featured: false
    },
    {
      name: 'Bathurst Autofest 2027',
      date: '2027-03-05',
      state: 'NSW',
      suburb: 'Bathurst',
      venue: 'Mount Panorama',
      type: 'Track Day',
      organiser: 'Autofest',
      url: 'https://www.autofest.com.au/artists/bathurst-autofest',
      featured: false
    },
    {
      name: 'CRUIZ\'N 4 EPILEPSY Car, Bike, Truck & 4x4 Show',
      date: '2027-03-21',
      state: 'NSW',
      suburb: 'Carcoar',
      venue: 'Central Tablelands Livestock Exchange',
      type: 'Car Show',
      organiser: 'CRUIZ\'N 4 EPILEPSY',
      url: 'https://www.eventbrite.com.au/e/cruizn-4-epilepsy-1st-annual-car-bike-truck-4x4-show-tickets-1995843405352',
      featured: false
    },
    {
      name: 'Street Machine Summernats 39',
      date: '2027-01-07',
      state: 'ACT',
      suburb: 'Mitchell',
      venue: 'Exhibition Park in Canberra',
      type: 'Car Show',
      organiser: 'Summernats',
      url: 'https://www.summernats.com.au/',
      featured: false
    },
    {
      name: 'Enthusiast Braddon Fringe Festival 2027',
      date: '2027-01-07',
      state: 'ACT',
      suburb: 'Braddon',
      venue: 'Lonsdale Street',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.act.gov.au/our-canberra/latest-news/2026/december/the-canberra-car-lovers-events-guide',
      featured: false
    },
    {
      name: '27th FX-FJ Holden Nationals',
      date: '2027-01-02',
      state: 'TAS',
      suburb: 'Latrobe',
      venue: 'Bells Parade',
      type: 'Car Show',
      organiser: 'FX-FJ Holden Car Club',
      url: 'https://www.fxfjnats.com.au/',
      featured: false
    },
    {
      name: 'Classic Cars and Coffee at Georgetown',
      date: '2027-01-03',
      state: 'TAS',
      suburb: 'George Town',
      venue: 'Don Mario\'s',
      type: 'Car Meet',
      organiser: '',
      url: 'https://www.jagtas.org.au/event/11463/?instance_id=4350',
      featured: false
    },
    {
      name: 'Classics at the Beach',
      date: '2027-01-03',
      state: 'TAS',
      suburb: 'Lower Sandy Bay',
      venue: 'Beach Road',
      type: 'Car Meet',
      organiser: '',
      url: 'https://www.jagtas.org.au/event/classics-at-the-beach/?instance_id=2552',
      featured: false
    },
    {
      name: 'Classic Vehicle Display',
      date: '2027-01-16',
      state: 'TAS',
      suburb: 'Hobart',
      venue: 'Parliament Lawns',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.jagtas.org.au/event/classic-vehicle-display/?instance_id=5531',
      featured: false
    },
    {
      name: 'Coffee and Cars at Richmond',
      date: '2027-01-17',
      state: 'TAS',
      suburb: 'Richmond',
      venue: 'Amaze Car Park',
      type: 'Car Meet',
      organiser: '',
      url: 'https://www.jagtas.org.au/event/coffee-and-cars-at-richmond/?instance_id=5098',
      featured: false
    },
    {
      name: 'Port Sorell Car and Bike Show',
      date: '2027-01-17',
      state: 'TAS',
      suburb: 'Port Sorell',
      venue: 'Port Sorell Cricket Ground',
      type: 'Car Show',
      organiser: '',
      url: 'https://www.jagtas.org.au/event/port-sorell-car-and-bike-show/?instance_id=4772',
      featured: false
    },
    {
      name: 'EuroTas 2027',
      date: '2027-02-14',
      state: 'TAS',
      suburb: 'Invermay',
      venue: 'National Automobile Museum of Tasmania',
      type: 'Car Show',
      organiser: 'National Automobile Museum of Tasmania',
      url: 'https://www.discovertasmania.com.au/things-to-do/festivals-and-events/eurotas-2027/',
      featured: false
    },
    {
      name: 'Japanese Classics Tasmania 2027',
      date: '2027-02-28',
      state: 'TAS',
      suburb: 'Invermay',
      venue: 'National Automobile Museum of Tasmania',
      type: 'Car Show',
      organiser: 'National Automobile Museum of Tasmania',
      url: 'https://www.discovertasmania.com.au/things-to-do/festivals-and-events/japanese-classics-tasmania-2027/',
      featured: false
    },
    {
      name: 'Tyrepower Tasmania Super 440',
      date: '2027-03-12',
      state: 'TAS',
      suburb: 'Perth',
      venue: 'Symmons Plains Raceway',
      type: 'Track Day',
      organiser: 'Supercars',
      url: 'https://travel.supercars.com/2027-tasmania',
      featured: false
    },
    {
      name: 'Diesel Assault',
      date: '2027-01-08',
      state: 'QLD',
      suburb: 'Willowbank',
      venue: 'Willowbank Raceway',
      type: 'Track Day',
      organiser: 'Willowbank Raceway',
      url: 'https://willowbankraceway.com.au/',
      featured: false
    },
    {
      name: 'Australia Day Showdown',
      date: '2027-01-23',
      state: 'QLD',
      suburb: 'Willowbank',
      venue: 'Willowbank Raceway',
      type: 'Track Day',
      organiser: 'Willowbank Raceway',
      url: 'https://willowbankraceway.com.au/events/',
      featured: false
    },
    {
      name: 'BVRC Australia Day Event',
      date: '2027-01-26',
      state: 'QLD',
      suburb: 'Ormiston',
      venue: 'Ormiston State School',
      type: 'Car Show',
      organiser: 'Bayside Vehicle Restorers Club',
      url: 'https://baysideclub.org.au/major-events/australia_day_rally/',
      featured: false
    },
    {
      name: 'Australian 660 Radial Series',
      date: '2027-02-04',
      state: 'QLD',
      suburb: 'Willowbank',
      venue: 'Willowbank Raceway',
      type: 'Track Day',
      organiser: 'Willowbank Raceway',
      url: 'https://willowbankraceway.com.au/events/',
      featured: false
    },
    {
      name: 'Powercruise #101 QLD',
      date: '2027-02-04',
      state: 'QLD',
      suburb: 'Willowbank',
      venue: 'Queensland Raceway',
      type: 'Car Show',
      organiser: 'Powercruise',
      url: 'https://www.powercruise.com/',
      featured: false
    },
    {
      name: 'Selekt VOL IV',
      date: '2027-02-20',
      state: 'QLD',
      suburb: 'Eagleby',
      venue: 'Distillery Road Market',
      type: 'Car Show',
      organiser: 'Selekt Official',
      url: 'https://www.eventbrite.com.au/e/selekt-vol-iv-tickets-1985179923591',
      featured: false
    },
    {
      name: '2027 SSA Street Stock National Title',
      date: '2027-02-26',
      state: 'QLD',
      suburb: 'Kingaroy',
      venue: 'Kingaroy Speedway',
      type: 'Track Day',
      organiser: 'Speedway Sedans Australia',
      url: 'https://speedwaysedans.com/date-amendment-for-2027-ssa-street-stock-title/',
      featured: false
    },
    {
      name: 'Australian Speedcars National Championship',
      date: '2027-03-05',
      state: 'QLD',
      suburb: 'Toowoomba',
      venue: 'Toowoomba Speedway',
      type: 'Track Day',
      organiser: 'Speedway Australia',
      url: 'https://www.speedwayaustralia.org/australian-championship/',
      featured: false
    },
    {
      name: 'Forever 26 March Madness',
      date: '2027-03-20',
      state: 'QLD',
      suburb: 'Bundaberg',
      venue: 'Carina Speedway',
      type: 'Track Day',
      organiser: 'Bundy Skids & Motorama',
      url: 'https://www.bundyskidsandmotorama.com.au',
      featured: false
    },
    {
      name: 'Australian Modlites National Championship',
      date: '2027-03-26',
      state: 'QLD',
      suburb: 'Maryborough',
      venue: 'Maryborough Speedway',
      type: 'Track Day',
      organiser: 'Speedway Australia',
      url: 'https://www.speedwayaustralia.org/australian-championship/',
      featured: false
    },
    {
      name: 'High Limit International: Perth',
      date: '2026-12-28',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: 'Perth Motorplex',
      url: 'https://www.motorplex.com.au/schedules',
      featured: false
    },
    {
      name: 'Slinglift Speedweek Finale',
      date: '2027-01-08',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: 'Perth Motorplex',
      url: 'https://www.motorplex.com.au/schedules',
      featured: false
    },
    {
      name: 'NDRC Summer Slam',
      date: '2027-01-15',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: 'National Drag Racing Championship',
      url: 'https://nationaldragracing.com.au/season-four-is-go-ndrc-announces-2027-dates-as-2026-fight-roars-to-a-close/',
      featured: false
    },
    {
      name: 'Repco Motorvation 40',
      date: '2027-01-29',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: '',
      url: 'https://motorvation.com.au/',
      featured: false
    },
    {
      name: 'Barbagallo Australian Mr Sprintcar Nationals',
      date: '2027-02-05',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: 'Perth Motorplex',
      url: 'https://www.motorplex.com.au/schedules',
      featured: false
    },
    {
      name: 'Mega Week Nationals',
      date: '2027-02-19',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: 'Perth Motorplex',
      url: 'https://www.motorplex.com.au/schedules',
      featured: false
    },
    {
      name: 'Dirty Deeds Bike and Car Show',
      date: '2027-02-20',
      state: 'WA',
      suburb: 'Pinjarra',
      venue: 'Sir Ross McLarty Sports Precinct',
      type: 'Car Show',
      organiser: 'Dirty Deeds',
      url: 'https://www.murray.wa.gov.au/events/dirty-deeds-bike-and-car-show/1119',
      featured: false
    },
    {
      name: 'Nautical Drive Festival 2027',
      date: '2027-02-20',
      state: 'WA',
      suburb: 'Busselton',
      venue: 'Barnard Park',
      type: 'Car Show',
      organiser: 'Nautical Drive Festival',
      url: 'https://www.eventbrite.com.au/e/nautical-drive-festival-2027-tickets-2001611720538',
      featured: false
    },
    {
      name: 'Bumpers N Beats 2027',
      date: '2027-02-27',
      state: 'WA',
      suburb: 'Bunbury',
      venue: 'Bicentennial Square',
      type: 'Car Show',
      organiser: 'Bunbury Geographe Motor Museum',
      url: 'https://www.bumpersnbeats.com.au/',
      featured: false
    },
    {
      name: 'NDRC Westernationals',
      date: '2027-02-27',
      state: 'WA',
      suburb: 'Kwinana Beach',
      venue: 'Perth Motorplex',
      type: 'Track Day',
      organiser: 'National Drag Racing Championship',
      url: 'https://nationaldragracing.com.au/season-four-is-go-ndrc-announces-2027-dates-as-2026-fight-roars-to-a-close/',
      featured: false
    },
    {
      name: 'Round 1 WASCC Championship',
      date: '2027-02-27',
      state: 'WA',
      suburb: 'Neerabup',
      venue: 'MotorMall Wanneroo Raceway',
      type: 'Track Day',
      organiser: 'WA Sporting Car Club',
      url: 'https://wascc.com.au/events/round-1-wascc-championship/',
      featured: false
    },
    {
      name: 'Rubber Rampage 2027',
      date: '2027-03-12',
      state: 'WA',
      suburb: 'Collie',
      venue: 'Collie Motorplex',
      type: 'Track Day',
      organiser: 'Rubber Rampage',
      url: 'https://rubberrampage.com/',
      featured: false
    },
    {
      name: 'Wheatbelt Motor Mayhem',
      date: '2027-03-19',
      state: 'WA',
      suburb: 'Kellerberrin',
      venue: 'Woodstock Kellerberrin',
      type: 'Track Day',
      organiser: 'Wheatbelt Motor Mayhem',
      url: 'https://www.trybooking.com/DRVQP',
      featured: false
    },
    {
      name: 'OUTPACE',
      date: '2027-03-20',
      state: 'WA',
      suburb: 'Neerabup',
      venue: 'Motormall Wanneroo Raceway',
      type: 'Track Day',
      organiser: 'PACE',
      url: 'https://megatix.com.au/events/outpace2027',
      featured: false
    },
    {
      name: 'Brandt Sprintcars Speedweek',
      date: '2026-12-28',
      state: 'SA',
      suburb: 'Mount Gambier',
      venue: 'Borderline Speedway',
      type: 'Track Day',
      organiser: 'Borderline Speedway',
      url: 'https://www.borderlinespeedway.com.au/calendar',
      featured: false
    },
    {
      name: 'Cruise On 2027',
      date: '2027-01-15',
      state: 'SA',
      suburb: 'Tanunda',
      venue: 'Tanunda',
      type: 'Cruise Night',
      organiser: 'Valley Hot Rodders',
      url: 'https://valleyhotrodders.com.au/cruise-on-2027/',
      featured: false
    },
    {
      name: '33rd Kings Sprintcar Challenge',
      date: '2027-01-21',
      state: 'SA',
      suburb: 'Mount Gambier',
      venue: 'Borderline Speedway',
      type: 'Track Day',
      organiser: 'Borderline Speedway',
      url: 'https://www.borderlinespeedway.com.au/calendar',
      featured: false
    },
    {
      name: 'XFest',
      date: '2027-02-13',
      state: 'SA',
      suburb: 'Mallala',
      venue: 'Mallala Motorsport Park',
      type: 'Track Day',
      organiser: 'Xtreme Performance Clutch',
      url: 'https://www.trybooking.com/au/event/1593035',
      featured: false
    },
    {
      name: 'Corvettes Rock the Bay 2027',
      date: '2027-02-14',
      state: 'SA',
      suburb: 'Glenelg',
      venue: 'Wigley Reserve',
      type: 'Car Show',
      organiser: 'Corvette Club of South Australia',
      url: 'https://corvetteclubofsouthaustralia.com.au/?view=article&id=310:crtb-2027&catid=2',
      featured: false
    },
    {
      name: 'All British Day 2027',
      date: '2027-02-28',
      state: 'SA',
      suburb: 'Echunga',
      venue: 'Echunga Recreation Grounds',
      type: 'Car Show',
      organiser: 'All British Day',
      url: 'https://www.allbritishday.com/entrant-information',
      featured: false
    },
    {
      name: '37th Corvette Nationals 2027',
      date: '2027-03-05',
      state: 'SA',
      suburb: 'Adelaide',
      venue: 'Adelaide Oval',
      type: 'Car Show',
      organiser: 'Corvette Club of South Australia',
      url: 'https://www.corvetteclubofsouthaustralia.com.au',
      featured: false
    },
    {
      name: 'CandyNats Adelaide',
      date: '2027-03-06',
      state: 'SA',
      suburb: 'Mallala',
      venue: 'Mallala Motorsport Park',
      type: 'Car Show',
      organiser: 'CandyNats',
      url: 'https://candynats.com',
      featured: false
    },
    {
      name: 'Classics on the Park 2027',
      date: '2027-03-14',
      state: 'SA',
      suburb: 'Paradise',
      venue: 'Thorndon Park Reserve',
      type: 'Car Show',
      organiser: 'Rotary Club of Campbelltown',
      url: 'https://www.trybooking.com/au/event/1681453',
      featured: false
    },
    {
      name: 'Adelaide Chrysler Festival 2027',
      date: '2027-03-19',
      state: 'SA',
      suburb: 'Tailem Bend',
      venue: 'The Bend Motorsport Park',
      type: 'Car Show',
      organiser: 'Chrysler Car Club of South Australia',
      url: 'https://cccsa.net.au/acf/',
      featured: false
    },
    {
      name: '2027 Hot 100 Australia Day Ute Run',
      date: '2027-01-26',
      state: 'NT',
      suburb: 'Hidden Valley',
      venue: 'Hidden Valley Raceway',
      type: 'Cruise Night',
      organiser: 'Variety NT',
      url: 'https://events.humanitix.com/2027-australia-day-ute-run-b4knpae6',
      featured: false
    },
    {
      name: 'Arunga Park Speedway race meeting',
      date: '2027-02-13',
      state: 'NT',
      suburb: 'Alice Springs',
      venue: 'Arunga Park Speedway',
      type: 'Track Day',
      organiser: 'Arunga Park Speedway',
      url: 'https://arungapark.com.au/race-events',
      featured: false
    }
  ]
};
