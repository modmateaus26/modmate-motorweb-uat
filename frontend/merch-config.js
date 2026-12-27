/* ShopTheBuild merch catalogue.
   Edit this file to change products, colours or prices.
   priceCents is Australian cents: 6400 is A$64. Every colour of a garment
   uses the same price.

   Checkout posts to https://api.shopthebuild.com.au/api/create-merch-checkout-session
   with { items: [{ sku, colour, size, option, quantity }], successUrl, cancelUrl }.
   The hoodie sku is jumper. Garment sizes are S–XXL. Caps are one size, adjustable.

   Australian shipping is A$9.95 flat, free over A$100.

   Each product lists only Printful colours that checkout can fulfil.
   Lime is tee-only. Hoodie and cap have no Lime colour. */
window.MERCH_ENABLED = true;
window.MERCH_API_BASE = 'https://api.shopthebuild.com.au';
window.MERCH_SHIPPING_CENTS = 995;
window.MERCH_FREE_SHIPPING_OVER_CENTS = 10000;
window.MERCH_SHIPPING_NOTE = 'A$9.95 flat AU shipping (free over A$100).';

window.MERCH_COLOURS = [
  {id: 'black', name: 'Black', swatch: '#2B2D31'},
  {id: 'navy', name: 'Navy', swatch: '#1A2330'},
  {id: 'forest-green', name: 'Forest Green', swatch: '#1A3B23'},
  {id: 'spruce', name: 'Spruce', swatch: '#183A31'},
  {id: 'maroon', name: 'Maroon', swatch: '#47001B'},
  {id: 'white', name: 'White', swatch: '#F4F5F2'},
  {id: 'light-blue', name: 'Light Blue', swatch: '#A1C5E1'},
  {id: 'sport-grey', name: 'Sport Grey', swatch: '#9B969C'},
  {id: 'sand', name: 'Sand', swatch: '#D6C0AB'},
  {id: 'stone', name: 'Stone', swatch: '#D6BDAD'},
  {id: 'dark-grey', name: 'Dark Grey', swatch: '#39353A'},
  {id: 'cranberry', name: 'Cranberry', swatch: '#A3001B'},
  {id: 'lime', name: 'Lime', swatch: '#A3E05A'}
];

window.MERCH_PRODUCTS = [
  {
    id: 'jumper',
    sku: 'jumper',
    category: 'Hoodies',
    name: 'Sleeve-print hoodie',
    summary: 'A hoodie with the Build Spec emblem on the chest and down both sleeves.',
    priceCents: 6400,
    sizes: ['S', 'M', 'L', 'XL', 'XXL'],
    frame: 'portrait',
    colours: ['black', 'navy', 'forest-green', 'maroon', 'white', 'light-blue', 'sport-grey', 'sand'],
    images: {
      black: {front: 'merch/jumper-black.webp'},
      navy: {front: 'merch/jumper-navy.webp'},
      'forest-green': {front: 'merch/jumper-forest-green.webp'},
      maroon: {front: 'merch/jumper-maroon.webp'},
      white: {front: 'merch/jumper-white.webp'},
      'light-blue': {front: 'merch/jumper-baby-blue.webp'},
      'sport-grey': {front: 'merch/jumper-grey-marle.webp'},
      sand: {front: 'merch/jumper-sand.webp'}
    }
  },
  {
    id: 'tee',
    sku: 'tee',
    category: 'Tees',
    name: 'Build Spec tee',
    summary: 'Small chest emblem on the front. The full Build Spec graphic is on the back.',
    priceCents: 4000,
    sizes: ['S', 'M', 'L', 'XL', 'XXL'],
    frame: 'portrait',
    colours: ['black', 'navy', 'forest-green', 'maroon', 'white', 'light-blue', 'sport-grey', 'sand', 'lime'],
    images: {
      black: {front: 'merch/tee-black-front.webp', back: 'merch/tee-black-back.webp'},
      navy: {front: 'merch/tee-navy-front.webp', back: 'merch/tee-navy-back.webp'},
      'forest-green': {front: 'merch/tee-forest-green-front.webp', back: 'merch/tee-forest-green-back.webp'},
      maroon: {front: 'merch/tee-maroon-front.webp', back: 'merch/tee-maroon-back.webp'},
      white: {front: 'merch/tee-white-front.webp', back: 'merch/tee-white-back.webp'},
      'light-blue': {front: 'merch/tee-baby-blue-front.webp', back: 'merch/tee-baby-blue-back.webp'},
      'sport-grey': {front: 'merch/tee-grey-marle-front.webp', back: 'merch/tee-grey-marle-back.webp'},
      sand: {front: 'merch/tee-sand-front.webp', back: 'merch/tee-sand-back.webp'},
      lime: {front: 'merch/tee-volt-lime-front.webp', back: 'merch/tee-volt-lime-back.webp'}
    }
  },
  {
    id: 'cap',
    sku: 'cap',
    category: 'Hats',
    name: 'Build Spec cap',
    summary: 'Structured cap with the Build Spec emblem on the front. Adjustable back.',
    priceCents: 3000,
    adjustable: true,
    frame: 'square',
    colours: ['black', 'navy', 'spruce', 'white', 'light-blue', 'stone', 'dark-grey', 'cranberry'],
    images: {
      black: {front: 'merch/cap-black.webp'},
      navy: {front: 'merch/cap-navy.webp'},
      spruce: {front: 'merch/cap-forest-green.webp'},
      white: {front: 'merch/cap-white.webp'},
      'light-blue': {front: 'merch/cap-baby-blue.webp'},
      stone: {front: 'merch/cap-sand.webp'},
      'dark-grey': {front: 'merch/cap-dark-grey.webp'},
      cranberry: {front: 'merch/cap-cranberry.webp'}
    }
  },
  {
    id: 'pants', category: 'Pants', name: 'Build Spec wide-leg jeans', preview: true,
    summary: 'Washed graphite denim with a loose fit, curved knee panels, contrast piping and one centred SHOPTHEBUILD wordmark across the waistband.',
    colours: ['graphite'],
    images: {graphite: {front: 'merch/pants-graphite.webp?v=3'}}
  }
];
