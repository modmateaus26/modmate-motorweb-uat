/* ShopTheBuild merch catalogue.
   Edit this file to change products, colours or prices.
   priceCents is Australian cents: 6400 is A$64. Every colour of a garment
   uses the same price.

   Checkout posts to https://api.shopthebuild.com.au/api/create-merch-checkout-session
   with { items: [{ sku, colour, size, option, quantity }], successUrl, cancelUrl }.
   The hoodie sku is jumper. Garment sizes are S–XXL. Caps are one size, adjustable.

   Australian shipping is A$9.95 flat, free over A$100.

   Baby Blue, White and Black use the original mockups. Grey Marle, Navy,
   Forest Green, Maroon, Sand and Volt Lime are the same garments recolored.
   The graphite jumper, charcoal tee and black cap are sold as Black.

   orderableColours lists Printful colours that checkout can fulfil today.
   Other swatches stay visible as Coming soon until a Printful variant exists. */
window.MERCH_ENABLED = true;
window.MERCH_API_BASE = 'https://api.shopthebuild.com.au';
window.MERCH_SHIPPING_CENTS = 995;
window.MERCH_FREE_SHIPPING_OVER_CENTS = 10000;
window.MERCH_SHIPPING_NOTE = 'A$9.95 flat AU shipping (free over A$100).';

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
    sku: 'jumper',
    category: 'Hoodies',
    name: 'Sleeve-print hoodie',
    summary: 'A hoodie with the Build Spec emblem on the chest and down both sleeves.',
    priceCents: 6400,
    sizes: ['S', 'M', 'L', 'XL', 'XXL'],
    frame: 'portrait',
    colours: ['baby-blue', 'white', 'black', 'grey-marle', 'navy', 'forest-green', 'maroon', 'sand', 'volt-lime'],
    orderableColours: ['black', 'navy', 'forest-green', 'maroon'],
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
    sku: 'tee',
    category: 'Tees',
    name: 'Build Spec tee',
    summary: 'Small chest emblem on the front. The full Build Spec graphic is on the back.',
    priceCents: 4000,
    sizes: ['S', 'M', 'L', 'XL', 'XXL'],
    frame: 'portrait',
    colours: ['baby-blue', 'white', 'black', 'grey-marle', 'navy', 'forest-green', 'maroon', 'sand', 'volt-lime'],
    orderableColours: ['black', 'navy', 'forest-green', 'maroon'],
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
    sku: 'cap',
    category: 'Hats',
    name: 'Build Spec cap',
    summary: 'Structured cap with the Build Spec emblem on the front. Adjustable back.',
    priceCents: 3000,
    adjustable: true,
    frame: 'square',
    colours: ['baby-blue', 'white', 'black', 'grey-marle', 'navy', 'forest-green', 'maroon', 'sand', 'volt-lime'],
    orderableColours: ['black', 'navy', 'forest-green'],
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
    id: 'pants', category: 'Pants', name: 'Build Spec wide-leg jeans', preview: true,
    summary: 'Washed graphite denim with a loose fit, curved knee panels, contrast piping and one centred SHOPTHEBUILD wordmark across the waistband.',
    colours: ['graphite'],
    images: {graphite: {front: 'merch/pants-graphite.webp?v=3'}}
  }
];
