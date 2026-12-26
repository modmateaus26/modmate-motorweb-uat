/* ShopTheBuild merch catalogue.
   Edit this file to change products, colours, sizes or prices.
   priceCents is Australian cents: 6400 is A$64.

   These five Printful products are the only items that can be purchased.
   Hoodie, tee and sticker use Printful local AU fulfilment.
   Cap and mug ship to Australia.

   Checkout posts to https://api.shopthebuild.com.au/api/create-merch-checkout-session
   with { items: [{ sku, colour, size, option, quantity }], successUrl, cancelUrl }.
   Garment sizes are S–2XL. Cap size is one-size. Sticker sizes are 3x3 and 4x4.
   Mug sizes are 11oz and 15oz. The option field carries the same sticker or mug
   choice so the checkout line stays explicit.

   Australian shipping is A$9.95 flat, free over A$100. */
window.MERCH_ENABLED = true;
window.MERCH_API_BASE = 'https://api.shopthebuild.com.au';
window.MERCH_SHIPPING_CENTS = 995;
window.MERCH_FREE_SHIPPING_OVER_CENTS = 10000;
window.MERCH_SHIPPING_NOTE = 'A$9.95 flat AU shipping (free over A$100). Printed on demand and shipped straight to you via Printful.';

window.MERCH_COLOURS = [
  {id: 'black', name: 'Black', swatch: '#2B2D31'},
  {id: 'white', name: 'White', swatch: '#F4F5F2'}
];

window.MERCH_PRODUCTS = [
  {
    id: 'hoodie',
    sku: 'hoodie',
    category: 'Hoodies',
    name: 'Build Spec Hoodie',
    summary: 'Black hoodie with the Build Spec emblem. Printful local AU fulfilment. Sizes S–2XL.',
    priceCents: 6400,
    sizes: ['S', 'M', 'L', 'XL', '2XL'],
    frame: 'portrait',
    fulfilment: 'Printful local AU fulfilment',
    colours: ['black'],
    images: {
      black: {front: 'merch/jumper-black.webp'}
    }
  },
  {
    id: 'tee',
    sku: 'tee',
    category: 'Tees',
    name: 'Build Spec Tee',
    summary: 'Black tee with a small chest emblem and the full Build Spec graphic on the back. Printful local AU fulfilment. Sizes S–2XL.',
    priceCents: 4000,
    sizes: ['S', 'M', 'L', 'XL', '2XL'],
    frame: 'portrait',
    fulfilment: 'Printful local AU fulfilment',
    colours: ['black'],
    images: {
      black: {front: 'merch/tee-black-front.webp', back: 'merch/tee-black-back.webp'}
    }
  },
  {
    id: 'cap',
    sku: 'cap',
    category: 'Caps',
    name: 'Build Spec Cap',
    summary: 'Black Classic Dad Hat with the Build Spec emblem. One size. Ships to Australia.',
    priceCents: 3000,
    sizes: ['one-size'],
    sizeLabels: {'one-size': 'One size'},
    frame: 'square',
    fulfilment: 'Ships to Australia',
    colours: ['black'],
    images: {
      black: {front: 'merch/cap-black.webp'}
    }
  },
  {
    id: 'sticker',
    sku: 'sticker',
    category: 'Stickers',
    name: 'Build Spec Sticker',
    summary: 'White kiss-cut die-cut vinyl sticker. Printful local AU fulfilment. Choose 3"×3" or 4"×4".',
    priceCents: 700,
    frame: 'square',
    fulfilment: 'Printful local AU fulfilment',
    badge: 'sticker',
    colours: ['white'],
    options: [
      {id: '3x3', name: '3"×3"', priceCents: 700},
      {id: '4x4', name: '4"×4"', priceCents: 700}
    ],
    images: {
      white: {}
    }
  },
  {
    id: 'mug',
    sku: 'mug',
    category: 'Mugs',
    name: 'Build Spec Mug',
    summary: 'Black glossy ceramic mug. Ships to Australia. Choose 11oz or 15oz.',
    priceCents: 2400,
    frame: 'square',
    fulfilment: 'Ships to Australia',
    badge: 'mug',
    colours: ['black'],
    options: [
      {id: '11oz', name: '11oz', priceCents: 2400},
      {id: '15oz', name: '15oz', priceCents: 2400}
    ],
    images: {
      black: {}
    }
  }
];
