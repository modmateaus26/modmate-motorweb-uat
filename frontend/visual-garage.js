// Generic side view. No physical dimensions or performance are inferred.
(() => {
  const root = document.getElementById('visualGarage');
  const compare = root.querySelector('button');
  const summary = root.querySelector('output');
  const wheel = x => `
    <g transform="translate(${x} 157)">
      <circle r="39" fill="#101518" stroke="#515c65" stroke-width="2"/>
      <circle class="vg-tyre" r="34" fill="none" stroke="#343e46" stroke-width="4" stroke-dasharray="3 3"/>
      <circle r="26" fill="#263139" stroke="#a8b2bb" stroke-width="3"/>
      <circle r="18" fill="#59656c"/>
      <path class="vg-brake" d="M12 -15 Q26 0 12 15 L6 10 Q14 0 6 -10Z" fill="#343d43"/>
      ${[0,72,144,216,288].map(a => `<path transform="rotate(${a})" d="M-3 0L-2 -25H5L3 0Z" fill="#bbc5cc"/>`).join('')}
      <circle r="7" fill="#283136" stroke="#d8e0e6" stroke-width="2"/>
    </g>`;
  root.querySelector('svg').innerHTML = `
    <defs>
      <linearGradient id="vg-metal" x2="0" y2="1">
        <stop stop-color="#eef3f6"/><stop offset=".57" stop-color="#99abb8"/>
        <stop offset=".64" stop-color="#d5dfe5"/><stop offset="1" stop-color="#687987"/>
      </linearGradient>
      <pattern id="vg-grid" width="32" height="32" patternUnits="userSpaceOnUse">
        <path d="M0 32V0H32" fill="none" stroke="#303c44"/>
      </pattern>
    </defs>
    <path fill="url(#vg-grid)" d="M0 0H600V197H0Z"/>
    <path d="M20 197H580" stroke="#78838a"/>
    <ellipse cx="300" cy="192" rx="252" ry="10" fill="#090f12"/>
    <g class="vg-shell">
      <path class="vg-exhaust" d="M42 161H93" stroke="#74848c" stroke-width="7"/>
      <path class="vg-paint" fill="url(#vg-metal)" d="M46 110L57 91L159 80Q204 42 262 40L330 41Q354 42 434 91L530 106L559 125L563 161L505 167A48 48 0 1 0 411 167H191A48 48 0 1 0 97 167L47 157L39 136Z"/>
      <path class="vg-window" fill="#23333e" d="M165 87Q222 44 289 48L274 89ZM301 48L331 49Q355 52 415 91L290 89Z"/>
      <path fill="none" stroke="#586b77" d="M287 94L282 148L383 150L397 96M50 113L528 110"/>
      <path stroke="#e9f6ff" stroke-width="7" d="M506 116L547 122"/>
      <path stroke="#f45d56" stroke-width="8" d="M47 103L94 105"/>
      <path stroke="#26343b" stroke-width="4" d="M295 102H314M517 149H559M196 161H405"/>
      <path class="vg-spring" d="M206 157H395" stroke="transparent" stroke-width="4"/>
    </g>${wheel(144)}${wheel(458)}`;
  const paint = root.querySelector('.vg-paint');
  const glass = root.querySelector('.vg-window');
  const coupe = [paint.getAttribute('d'), glass.getAttribute('d')];
  const profiles = {
    hatch: ['M46 110L68 50Q76 37 125 37L323 39Q355 41 434 91', 'M76 87L95 47H189L176 88ZM202 47H289L274 89ZM301 48L331 49Q355 52 415 91L290 89Z'],
    sedan: ['M46 110L56 85L134 80L208 41L330 41Q354 42 434 91', 'M151 87L217 48H289L274 89ZM301 48L331 49Q355 52 415 91L290 89Z'],
    ute: ['M46 110L52 83H228V40H330Q354 42 434 91', 'M238 48H289L274 89H238ZM301 48L331 49Q355 52 415 91L290 89Z']
  };
  let highlights = [], hidden = 0;
  function draw(stock) {
    root.classList.toggle('vg-stock', stock);
    compare.setAttribute('aria-pressed', String(stock));
    compare.textContent = stock ? 'Show my build' : 'Show stock';
    compare.disabled = highlights.length === 0;
    summary.textContent = stock ? 'Stock reference' : highlights.join(' · ') || 'Select a wrap, tyres, brakes, suspension or exhaust to preview changes.';
    if (!stock && hidden) summary.textContent += ' · ' + hidden + ' selected without a visual preview';
  }
  compare.onclick = () => draw(!root.classList.contains('vg-stock'));
  window.updateVisualGarage = (mods, vehicle, body = '') => {
    const shape = /^(sportback|hatch|hatchback)$/i.test(body) ? 'hatch'
      : /^(sedan|saloon)$/i.test(body) ? 'sedan' : /^ute$/i.test(body) ? 'ute' : 'coupe';
    const profile = profiles[shape];
    paint.setAttribute('d', profile ? profile[0] + coupe[0].slice(coupe[0].indexOf('L530')) : coupe[0]);
    glass.setAttribute('d', profile ? profile[1] : coupe[1]);
    root.querySelector('svg').setAttribute('aria-label', 'Illustrative ' + shape + ' side view');
    root.querySelector('.vg-vehicle').textContent = [vehicle, body, 'Generic ' + shape + ' preview'].filter(Boolean).join(' · ');
    const shown = new Set();
    const names = mods.map(m => m.n);
    highlights = [];
    for (const [key,pattern,label] of [
      ['wrap',/^Vehicle wrap$/i,'Example wrap'], ['tyres',/^Performance tyres$/i,'Tyres'], ['brakes',/^Street brake package$/i,'Brakes'],
      ['lower',/^Suspension setup$/i,'Suspension'], ['pipe',/exhaust/i,'Exhaust']
    ]) {
      const matches = names.filter(n => pattern.test(n));
      matches.forEach(n => shown.add(n));
      const active = matches.length > 0;
      root.classList.toggle('vg-'+key,active);
      if (active) highlights.push(label);
    }
    hidden = names.length - shown.size;
    draw(false);
  };
})();
