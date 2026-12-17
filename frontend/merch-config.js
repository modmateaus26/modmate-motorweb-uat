/* ShopTheBuild merch catalogue.
   Edit this file to change products, colours or prices.
   priceCents is Australian cents: 6400 is A$64. Every colour of a garment
   uses the same price.

   The API on the production-au branch charges the same cents from merch.py.
   Update both before turning purchasing on.

   Purchasing stays off until fulfilment is confirmed.
   Set MERCH_ENABLED to true here, and set MERCH_ENABLED=true on the API.
   Both have to be on before Add to cart can open Stripe.

   Shipping is not included. The buyer pays shipping. Checkout, when it is
   switched on, collects an Australian address only and does not add a
   postage charge.

   Baby Blue, White and Black use the original mockups. Grey Marle, Navy,
   Forest Green, Maroon, Sand and Volt Lime are the same garments recolored.
   The graphite jumper, charcoal tee and black cap are sold as Black.
   Stickers stay on the original three artworks. */
window.MERCH_ENABLED = false;
window.MERCH_API_BASE = 'https://api.shopthebuild.com.au';
window.MERCH_SHIPPING_NOTE = 'Shipping is extra and paid by the buyer. Posted within Australia.';

window.MERCH_COLOURS = [
  {id: 'baby-blue', name: 'Baby Blue', swatch: '#B5D4EA'},
  {id: 'white', name: 'White', swatch: '#F4F5F2'},
  {id: 'black', name: 'Black', swatch: '#2B2D31'},
  {id: 'grey-marle', name: 'Grey Marle', swatch: '#AEAEAC'},
  {id: 'navy', name: 'Navy', swatch: '#182646'},
  {id: 'forest-green', name: 'Forest Green', swatch: '#12382A'},
  {id: 'maroon', name: 'Maroon', swatch: '#68202E'},
  {id: 'sand', name: 'Sand', swatch: '#CCB496'},
  {id: 'volt-lime', name: 'Volt Lime', swatch: '#C6FF00'}
];

window.MERCH_PRODUCTS = [
  {
    id: 'jumper',
    category: 'Jumpers',
    name: 'Sleeve-print jumper',
    summary: 'A hoodie with the Build Spec emblem on the chest and down both sleeves.',
    priceCents: 6400,
    sizes: ['S', 'M', 'L', 'XL', 'XXL'],
    frame: 'portrait',
    colours: ['baby-blue', 'white', 'black', 'grey-marle', 'navy', 'forest-green', 'maroon', 'sand', 'volt-lime'],
    images: {
      'baby-blue': {front: 'merch/jumper-baby-blue.webp'},
      white: {front: 'merch/jumper-white.webp'},
      black: {front: 'merch/jumper-black.webp'},
      'grey-marle': {front: 'merch/jumper-grey-marle.webp'},
      navy: {front: 'merch/jumper-navy.webp'},
      'forest-green': {front: 'merch/jumper-forest-green.webp'},
      maroon: {front: 'merch/jumper-maroon.webp'},
      sand: {front: 'merch/jumper-sand.webp'},
      'volt-lime': {front: 'merch/jumper-volt-lime.webp'}
    }
  },
  {
    id: 'tee',
    category: 'Tees',
    name: 'Build Spec tee',
    summary: 'Small chest emblem on the front. The full Build Spec graphic is on the back.',
    priceCents: 4000,
    sizes: ['S', 'M', 'L', 'XL', 'XXL'],
    frame: 'portrait',
    colours: ['baby-blue', 'white', 'black', 'grey-marle', 'navy', 'forest-green', 'maroon', 'sand', 'volt-lime'],
    images: {
      'baby-blue': {front: 'merch/tee-baby-blue-front.webp', back: 'merch/tee-baby-blue-back.webp'},
      white: {front: 'merch/tee-white-front.webp', back: 'merch/tee-white-back.webp'},
      black: {front: 'merch/tee-black-front.webp', back: 'merch/tee-black-back.webp'},
      'grey-marle': {front: 'merch/tee-grey-marle-front.webp', back: 'merch/tee-grey-marle-back.webp'},
      navy: {front: 'merch/tee-navy-front.webp', back: 'merch/tee-navy-back.webp'},
      'forest-green': {front: 'merch/tee-forest-green-front.webp', back: 'merch/tee-forest-green-back.webp'},
      maroon: {front: 'merch/tee-maroon-front.webp', back: 'merch/tee-maroon-back.webp'},
      sand: {front: 'merch/tee-sand-front.webp', back: 'merch/tee-sand-back.webp'},
      'volt-lime': {front: 'merch/tee-volt-lime-front.webp', back: 'merch/tee-volt-lime-back.webp'}
    }
  },
  {
    id: 'cap',
    category: 'Caps',
    name: 'Build Spec cap',
    summary: 'Structured cap with the Build Spec emblem on the front. One size, adjustable.',
    priceCents: 3000,
    adjustable: true,
    frame: 'square',
    colours: ['baby-blue', 'white', 'black', 'grey-marle', 'navy', 'forest-green', 'maroon', 'sand', 'volt-lime'],
    images: {
      'baby-blue': {front: 'merch/cap-baby-blue.webp'},
      white: {front: 'merch/cap-white.webp'},
      black: {front: 'merch/cap-black.webp'},
      'grey-marle': {front: 'merch/cap-grey-marle.webp'},
      navy: {front: 'merch/cap-navy.webp'},
      'forest-green': {front: 'merch/cap-forest-green.webp'},
      maroon: {front: 'merch/cap-maroon.webp'},
      sand: {front: 'merch/cap-sand.webp'},
      'volt-lime': {front: 'merch/cap-volt-lime.webp'}
    }
  },
  {
    id: 'stickers',
    category: 'Stickers',
    name: 'Sticker sheet',
    summary: 'A sheet of Build Spec stickers. Choose a single sheet or a 5-pack.',
    frame: 'wide',
    colours: ['baby-blue', 'white', 'black'],
    options: [
      {id: 'single', name: 'Single', priceCents: 400},
      {id: '5-pack', name: '5-pack', priceCents: 1200}
    ],
    images: {
      'baby-blue': {front: 'merch/stickers-baby-blue.webp'},
      white: {front: 'merch/stickers-white.webp'},
      black: {front: 'merch/stickers-black.webp'}
    }
  }
];
