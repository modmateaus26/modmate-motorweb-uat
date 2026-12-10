/* Example prices for the Holley parts customiser. Edit the numbers here.
   Set HOLLEY_CUSTOMISER_ENABLED to false to hide the tool. */
window.HOLLEY_CUSTOMISER_ENABLED = true;
window.HOLLEY_CUSTOMISER = {
  note: 'Example pricing, not a quote.',
  affiliation: 'ShopTheBuild is not affiliated with Holley.',
  models: [
    { id: 'carb-450', label: 'Carburettor, up to 450 CFM', kind: 'carb', price: 420 },
    { id: 'carb-600', label: 'Carburettor, 451–600 CFM', kind: 'carb', price: 510 },
    { id: 'carb-750', label: 'Carburettor, 601–750 CFM', kind: 'carb', price: 640 },
    { id: 'carb-850', label: 'Carburettor, 751 CFM and up', kind: 'carb', price: 730 },
    { id: 'efi', label: 'EFI throttle body', kind: 'efi', price: 780 },
    { id: 'pump', label: 'Fuel pump', kind: 'pump', price: 260 },
    { id: 'regulator', label: 'Fuel pressure regulator', kind: 'regulator', price: 150 }
  ],
  finishes: [
    { id: 'natural', label: 'Natural', price: 0 },
    { id: 'black', label: 'Black', price: 40 },
    { id: 'polished', label: 'Polished', price: 80 },
    { id: 'gold', label: 'Gold', price: 110 }
  ],
  jets: {
    primary: [60, 62, 64, 66, 68, 70, 72, 74, 76, 78],
    secondary: [68, 70, 72, 74, 76, 78, 80, 82, 84, 86],
    pricePerStep: 5
  },
  fuelLines: [
    { id: '6an', label: '-6AN', price: 0 },
    { id: '8an', label: '-8AN', price: 30 },
    { id: '10an', label: '-10AN', price: 55 }
  ]
};
