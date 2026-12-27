/* ShopTheBuild merch shop.
   MERCH_ENABLED true: Add to cart requires a size, then Buy opens Stripe
   Checkout with sku, colour, size and quantity on each line. */
(() => {
  const root = document.getElementById('merchShop');
  if (!root || !Array.isArray(window.MERCH_PRODUCTS)) return;

  const previewCents = {cap: 3900, jumper: 8900, tee: 4900};
  const enabled = window.MERCH_ENABLED === true;
  const colours = new Map((window.MERCH_COLOURS || []).map((colour) => [colour.id, colour]));
  const note = window.MERCH_SHIPPING_NOTE || 'A$9.95 flat AU shipping (free over A$100).';
  const shippingCents = Number(window.MERCH_SHIPPING_CENTS) || 995;
  const freeOverCents = Number(window.MERCH_FREE_SHIPPING_OVER_CENTS) || 10000;
  const api = String(window.MERCH_API_BASE || 'https://api.shopthebuild.com.au').replace(/\/$/, '');
  const cart = [];
  const cartPanel = document.getElementById('merchCart');
  const cartList = document.getElementById('merchCartList');
  const cartItems = document.getElementById('merchCartItems');
  const cartShipping = document.getElementById('merchCartShipping');
  const cartTotal = document.getElementById('merchCartTotal');
  const cartButton = document.getElementById('merchCheckout');
  const cartStatus = document.getElementById('merchCartStatus');

  function aud(cents) {
    const dollars = Number(cents) / 100;
    const text = Number.isInteger(dollars) ? String(dollars) : dollars.toFixed(2);
    return 'A$' + text;
  }

  function colourName(id) {
    const colour = colours.get(id);
    return colour ? colour.name : id;
  }

  function orderableColours(product) {
    return Array.isArray(product.orderableColours) ? product.orderableColours : product.colours;
  }

  function isOrderable(product, colourId) {
    return orderableColours(product).includes(colourId);
  }

  function defaultColour(product) {
    const available = orderableColours(product);
    return available[0] || product.colours[0];
  }

  function priceOf(product, optionId) {
    if (product.options) {
      const option = product.options.find((item) => item.id === optionId);
      return option ? option.priceCents : product.options[0].priceCents;
    }
    return product.priceCents;
  }

  function itemsTotal() {
    return cart.reduce((sum, line) => sum + line.priceCents * line.quantity, 0);
  }

  function shippingFor(total) {
    return total >= freeOverCents ? 0 : shippingCents;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function renderCart() {
    if (!cartPanel || !cartList || !cartTotal || !cartButton) return;
    cartList.replaceChildren();
    cart.forEach((line) => {
      const item = el('li');
      item.append(
        el('span', '', line.label),
        el('strong', '', aud(line.priceCents * line.quantity))
      );
      cartList.append(item);
    });
    const items = itemsTotal();
    const shipping = cart.length ? shippingFor(items) : 0;
    if (cartItems) cartItems.textContent = cart.length ? 'Items ' + aud(items) : '';
    if (cartShipping) {
      cartShipping.textContent = cart.length
        ? (shipping ? 'Shipping ' + aud(shipping) : 'Shipping free')
        : '';
    }
    cartTotal.textContent = cart.length ? 'Total ' + aud(items + shipping) : '';
    cartPanel.hidden = cart.length === 0;
    cartButton.hidden = !enabled || cart.length === 0;
    cartButton.disabled = !enabled || cart.length === 0;
    cartButton.textContent = enabled ? 'Buy' : 'Coming soon';
    cartButton.classList.toggle('is-ready', enabled && cart.length > 0);
  }

  function addLine(product, state) {
    if (!enabled) return;
    if (!isOrderable(product, state.colour)) return;
    if (product.sizes && !state.size) return;
    if (product.options && !state.option) return;
    const colour = colourName(state.colour);
    const option = product.options && product.options.find((item) => item.id === state.option);
    const sizeLabel = product.adjustable ? 'one size, adjustable' : (state.size ? 'size ' + state.size : '');
    const extra = [colour, sizeLabel, option ? option.name : ''].filter(Boolean).join(', ');
    const key = [product.id, state.colour, state.size || '', state.option || ''].join('|');
    const existing = cart.find((line) => line.key === key);
    if (existing) {
      existing.quantity = Math.min(5, existing.quantity + state.quantity);
    } else {
      cart.push({
        key,
        sku: product.sku || product.id,
        colour: state.colour,
        size: product.adjustable ? 'adjustable' : (state.size || ''),
        option: state.option || '',
        quantity: state.quantity,
        priceCents: priceOf(product, state.option),
        label: product.name + ' — ' + extra + (state.quantity > 1 ? ' × ' + state.quantity : '')
      });
    }
    renderCart();
    if (cartPanel) cartPanel.scrollIntoView({behavior: 'smooth', block: 'nearest'});
  }

  async function buy() {
    if (!enabled || !cart.length || !cartButton) return;
    if (cart.some((line) => {
      const product = window.MERCH_PRODUCTS.find((item) => (item.sku || item.id) === line.sku || item.id === line.sku);
      return product && !isOrderable(product, line.colour);
    })) {
      if (cartStatus) cartStatus.textContent = 'A colour in the cart is coming soon. Remove it before checkout.';
      return;
    }
    cartButton.disabled = true;
    if (cartStatus) cartStatus.textContent = 'Opening Stripe Checkout…';
    const page = location.href.split('#')[0].split('?')[0];
    try {
      const response = await fetch(api + '/api/create-merch-checkout-session', {
        method: 'POST',
        credentials: 'omit',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify({
          items: cart.map((line) => ({
            sku: line.sku,
            colour: line.colour,
            size: line.size,
            option: line.option,
            quantity: line.quantity
          })),
          successUrl: page + '?merch=success',
          cancelUrl: page + '?merch=cancelled'
        })
      });
      const data = await response.json().catch(() => ({}));
      if (data.url) {
        location.assign(data.url);
        return;
      }
      if (cartStatus) {
        cartStatus.textContent = data.error === 'merch disabled'
          ? 'Checkout is not available yet. Nothing has been charged.'
          : 'Checkout could not be opened. Nothing has been charged.';
      }
    } catch (error) {
      if (cartStatus) cartStatus.textContent = 'Checkout could not be reached. Nothing has been charged.';
    }
    cartButton.disabled = false;
  }

  if (cartButton) cartButton.addEventListener('click', buy);

  function previewOptions(name, cap = false, showColours = true) {
    const group = el('fieldset', 'preview-options');
    group.append(el('legend', '', name + ' · Proposed options'));
    if (showColours) {
      const label = el('label', '', 'Colour ');
      const select = el('select', 'preview-colour');
      const sample = el('span', 'colour-sample');
      select.append(new Option('Choose colour', ''));
      for (const colour of colours.values()) select.append(new Option(colour.name, colour.id));
      select.onchange = () => { sample.style.background = colours.get(select.value)?.swatch || 'transparent'; };
      label.append(sample, select);
      group.append(label);
    }
    const label = el('label', '', cap ? 'Adjustable fit' : 'Size');
    const sizes = el('select', 'preview-size');
    sizes.append(new Option('Choose size', ''));
    for (const range of ['Teen', 'Adult']) {
      const section = el('optgroup');
      section.label = range;
      const values = cap ? ['adjustable'] : range === 'Teen'
        ? ['10','12','14','16','18']
        : ['XXS','XS','S','M','L','XL','2XL','3XL','4XL','5XL','6XL','7XL','8XL'];
      for (const size of values) section.append(new Option(range + ' ' + size));
      sizes.append(section);
    }
    label.append(sizes);
    group.append(label);
    if (showColours) group.append(el('small', '', 'Swatch only. Artwork stays as shown.'));
    return group;
  }

  for (const article of document.querySelectorAll('.hoodie-range article')) {
    article.append(previewOptions(article.querySelector('h3').textContent.split(' · ')[0]));
  }

  function card(product) {
    const state = {
      colour: defaultColour(product),
      size: '',
      option: '',
      quantity: 1,
      back: false
    };
    const article = el('article', 'merch-card');
    article.id = product.id;

    const photo = el('div', 'merch-photo' + (product.frame === 'square' ? ' is-square' : product.frame === 'wide' ? ' is-wide' : ''));
    const front = el('img', 'is-front');
    front.width = 900;
    front.height = product.frame === 'square' ? 900 : product.frame === 'wide' ? 675 : 1200;
    photo.append(front);
    let back = null;
    if (product.images[state.colour] && product.images[state.colour].back) {
      photo.classList.add('has-back');
      back = el('img', 'is-back');
      back.width = 900;
      back.height = 1200;
      photo.append(back);
    }

    const body = el('div', 'merch-body');
    body.append(
      el('p', 'merch-kicker', product.category),
      el('h3', '', product.name),
      el('p', 'merch-price', ''),
      el('p', '', product.summary)
    );

    if (product.preview) {
      const styles = [
        [11900, 'Jeans', product.name, product.images.graphite.front, product.summary],
        [7900, 'Cuffed trackies', 'Ash marle cuffed trackies', 'merch/pants-trackies.webp', 'Relaxed fleece with elastic cuffs, a plain waistband and a single thigh logo.'],
        [7900, 'Straight-leg trackies', 'Ash marle straight-leg trackies', 'merch/pants-straight.webp', 'Relaxed fleece with open hems, fine side piping, a plain waistband and a single thigh logo.'],
        [10900, 'Cargos', 'Olive utility cargos', 'merch/pants-cargos.webp', 'Wide legs, bellows pockets and one SHOPTHEBUILD wordmark across the waistband.'],
        [6900, 'Leggings', 'High-rise black leggings', 'merch/pants-leggings.webp', 'Contoured seams and one SHOPTHEBUILD wordmark across the high waistband.']
      ];
      const choices = el('div', 'pants-choices');
      const title = body.querySelector('h3');
      title.setAttribute('aria-live', 'polite');
      const description = body.lastElementChild;
      body.querySelector('.merch-price').textContent = 'Concept preview';
      const options = el('div', 'fit-options');
      body.append(options);
      for (const [cents, label, name, src, summary] of styles) {
        const controls = previewOptions(label);
        const button = el('button', '', label);
        button.type = 'button';
        button.addEventListener('click', () => {
          for (const item of choices.children) item.setAttribute('aria-pressed', String(item === button));
          options.replaceChildren(controls);
          front.src = src;
          front.alt = name + ', design concept';
          title.textContent = name;
          body.querySelector('.merch-price').textContent = aud(cents) + ' · Concept preview';
          description.textContent = summary;
        });
        choices.append(button);
      }
      const straight = new URLSearchParams(location.search).get('style') === 'straight';
      (straight ? choices.children[2] : choices.firstElementChild).click();
      body.prepend(choices);
      article.append(photo, body);
      return article;
    }
    const colourField = el('fieldset', 'merch-field');
    const colourLegend = el('legend', '', 'Colour');
    const swatches = el('div', 'merch-swatches');
    swatches.setAttribute('role', 'group');
    swatches.setAttribute('aria-label', product.name + ' colour');
    colourField.append(colourLegend, swatches);

    let sizeField = null;
    const sizeButtons = [];
    if (product.sizes) {
      sizeField = el('fieldset', 'merch-field');
      const legend = el('legend', '', 'Size');
      const row = el('div', 'merch-sizes');
      row.setAttribute('role', 'group');
      row.setAttribute('aria-label', product.name + ' size');
      product.sizes.forEach((size) => {
        const button = el('button', '', size);
        button.type = 'button';
        button.dataset.size = size;
        button.setAttribute('aria-pressed', 'false');
        button.addEventListener('click', () => {
          state.size = size;
          sizeButtons.forEach((item) => item.setAttribute('aria-pressed', item === button ? 'true' : 'false'));
          paint();
        });
        sizeButtons.push(button);
        row.append(button);
      });
      sizeField.append(legend, row);
    }

    let optionField = null;
    const optionButtons = [];
    if (product.options) {
      optionField = el('fieldset', 'merch-field');
      const legend = el('legend', '', 'Option');
      const row = el('div', 'merch-options');
      product.options.forEach((option) => {
        const button = el('button', '', option.name + ' · ' + aud(option.priceCents));
        button.type = 'button';
        button.setAttribute('aria-pressed', 'false');
        button.addEventListener('click', () => {
          state.option = option.id;
          optionButtons.forEach((item) => item.setAttribute('aria-pressed', item === button ? 'true' : 'false'));
          paint();
        });
        optionButtons.push(button);
        row.append(button);
      });
      optionField.append(legend, row);
    }

    const qtyLabel = el('label', 'merch-field');
    qtyLabel.append(el('span', 'merch-label', 'Quantity'));
    const qty = document.createElement('select');
    [1, 2, 3, 4, 5].forEach((count) => {
      const option = el('option', '', String(count));
      option.value = String(count);
      qty.append(option);
    });
    qty.addEventListener('change', () => {
      state.quantity = Number(qty.value) || 1;
    });
    qtyLabel.append(qty);

    const views = el('div', 'merch-views');
    if (back) {
      const showFront = el('button', '', 'Front');
      const showBack = el('button', '', 'Back');
      showFront.type = 'button';
      showBack.type = 'button';
      function setSide(isBack) {
        state.back = isBack;
        photo.classList.toggle('is-showing-back', isBack);
        showFront.setAttribute('aria-pressed', isBack ? 'false' : 'true');
        showBack.setAttribute('aria-pressed', isBack ? 'true' : 'false');
      }
      showFront.addEventListener('click', () => setSide(false));
      showBack.addEventListener('click', () => setSide(true));
      setSide(false);
      views.append(showFront, showBack);
    }

    const buy = el('button', 'merch-buy', 'Coming soon');
    buy.type = 'button';
    const status = el('p', 'merch-status');
    status.setAttribute('role', 'status');
    const fit = el('p', 'merch-fit', product.adjustable && enabled ? 'One size, adjustable. ' + note : note);

    product.colours.forEach((id) => {
      const colour = colours.get(id) || {id: id, name: id, swatch: '#2B2D31'};
      const wrap = el('div', 'merch-swatch');
      const button = document.createElement('button');
      const comingSoon = !isOrderable(product, id);
      button.type = 'button';
      button.title = comingSoon ? colour.name + ' · Coming soon' : colour.name;
      button.setAttribute('aria-label', colour.name);
      button.style.background = colour.swatch;
      if (comingSoon) {
        button.classList.add('is-coming-soon');
        button.dataset.comingSoon = 'true';
      }
      button.addEventListener('click', () => {
        state.colour = id;
        paint();
      });
      wrap.append(button);
      if (comingSoon) wrap.append(el('span', 'merch-swatch-soon', 'Coming soon'));
      swatches.append(wrap);
    });

    function ready() {
      if (!isOrderable(product, state.colour)) return false;
      if (product.sizes && !state.size) return false;
      if (product.options && !state.option) return false;
      return true;
    }

    function paint() {
      const shots = product.images[state.colour] || {};
      const name = colourName(state.colour);
      front.src = shots.front || '';
      front.alt = product.name + ' in ' + name + (back ? ', front' : '');
      if (back) {
        back.src = shots.back || shots.front || '';
        back.alt = product.name + ' in ' + name + ', back';
      }
      swatches.querySelectorAll('button').forEach((button) => {
        button.setAttribute('aria-pressed', button.getAttribute('aria-label') === name ? 'true' : 'false');
      });
      colourLegend.textContent = isOrderable(product, state.colour)
        ? 'Colour · ' + name
        : 'Colour · ' + name + ' · Coming soon';
      const cents = product.options
        ? (state.option ? priceOf(product, state.option) : Math.min(...product.options.map((item) => item.priceCents)))
        : product.priceCents;
      const price = body.querySelector('.merch-price');
      price.textContent = !enabled && previewCents[product.id] ? aud(previewCents[product.id]) : (product.options && !state.option ? 'From ' : '') + aud(cents);
      const canAdd = enabled && ready();
      if (!enabled) buy.textContent = 'Coming soon';
      else if (!isOrderable(product, state.colour)) buy.textContent = 'Coming soon';
      else if (!ready()) buy.textContent = product.sizes ? 'Choose a size' : 'Choose an option';
      else buy.textContent = 'Add to cart';
      buy.disabled = !enabled || !isOrderable(product, state.colour);
      buy.classList.toggle('is-ready', canAdd);
      buy.setAttribute('aria-disabled', canAdd ? 'false' : 'true');
    }

    buy.addEventListener('click', () => {
      if (!isOrderable(product, state.colour)) {
        status.textContent = 'This colour is coming soon. Choose another colour to add to cart.';
        return;
      }
      if (product.sizes && !state.size) {
        status.textContent = enabled
          ? 'Choose a size.'
          : 'Choose a size. Checkout is not open yet. Nothing has been charged.';
        return;
      }
      if (product.options && !state.option) {
        status.textContent = enabled
          ? 'Choose an option.'
          : 'Choose an option. Checkout is not open yet. Nothing has been charged.';
        return;
      }
      if (!enabled) {
        status.textContent = 'Coming soon. Nothing has been charged.';
        return;
      }
      addLine(product, state);
      status.textContent = 'Added to cart.';
    });

    body.append(colourField);
    if (!enabled) body.append(previewOptions(product.category, product.adjustable, false));
    else if (sizeField) body.append(sizeField);
    if (optionField) body.append(optionField);
    if (enabled) body.append(qtyLabel);
    if (back) body.append(views);
    body.append(buy, status, fit);
    article.append(photo, body);
    paint();
    return article;
  }

  for (const id of ['cap','jumper','pants','tee']) {
    const product = window.MERCH_PRODUCTS.find(item => item.id === id);
    if (product) root.append(card(product));
  }
  renderCart();

  const params = new URLSearchParams(location.search);
  const banner = document.getElementById('merchBanner');
  if (banner && enabled && params.get('merch') === 'success') {
    banner.hidden = false;
    banner.textContent = 'If Stripe took the payment, the receipt is in your email. ' + note;
  } else if (banner && enabled && params.get('merch') === 'cancelled') {
    banner.hidden = false;
    banner.textContent = 'Checkout was cancelled. Nothing was charged.';
  }

})();
