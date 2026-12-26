/* ShopTheBuild merch shop.
   MERCH_ENABLED true: Add to cart requires a size or option, then Buy opens
   Stripe Checkout with sku, colour, size, option and quantity on each line. */
(() => {
  const root = document.getElementById('merchShop');
  if (!root || !Array.isArray(window.MERCH_PRODUCTS)) return;

  const enabled = window.MERCH_ENABLED === true;
  const colours = new Map((window.MERCH_COLOURS || []).map((colour) => [colour.id, colour]));
  const note = window.MERCH_SHIPPING_NOTE || 'A$9.95 flat AU shipping (free over A$100). Printed on demand and shipped straight to you via Printful.';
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

  function priceOf(product, optionId) {
    if (product.options) {
      const option = product.options.find((item) => item.id === optionId);
      return option ? option.priceCents : product.options[0].priceCents;
    }
    return product.priceCents;
  }

  function sizeLabel(product, size) {
    if (!size) return '';
    if (product.sizeLabels && product.sizeLabels[size]) return product.sizeLabels[size];
    if (size === 'one-size') return 'One size';
    return 'size ' + size;
  }

  function checkoutSize(product, state) {
    if (product.options) return state.option || '';
    return state.size || '';
  }

  function checkoutOption(product, state) {
    return product.options ? (state.option || '') : '';
  }

  function itemsTotal() {
    return cart.reduce((sum, line) => sum + line.priceCents * line.quantity, 0);
  }

  function shippingFor(total) {
    return total > freeOverCents ? 0 : shippingCents;
  }

  function el(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text != null) node.textContent = text;
    return node;
  }

  function badgeArt(product) {
    const art = el('div', 'merch-badge merch-badge-' + product.badge);
    art.setAttribute('role', 'img');
    art.setAttribute('aria-label', product.name);
    art.append(
      el('span', 'merch-badge-kicker', product.category),
      el('strong', '', 'Build Spec'),
      el('small', '', product.badge === 'mug' ? 'Black glossy ceramic' : 'Kiss-cut vinyl')
    );
    return art;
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
    if (!enabled || product.preview) return;
    if (product.sizes && !state.size) return;
    if (product.options && !state.option) return;
    const colour = colourName(state.colour);
    const option = product.options && product.options.find((item) => item.id === state.option);
    const extra = [colour, sizeLabel(product, state.size), option ? option.name : ''].filter(Boolean).join(', ');
    const size = checkoutSize(product, state);
    const optionId = checkoutOption(product, state);
    const key = [product.sku || product.id, state.colour, size, optionId].join('|');
    const existing = cart.find((line) => line.key === key);
    if (existing) {
      existing.quantity = Math.min(5, existing.quantity + state.quantity);
    } else {
      cart.push({
        key,
        sku: product.sku || product.id,
        colour: state.colour,
        size,
        option: optionId,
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

  function card(product) {
    const state = {
      colour: product.colours[0],
      size: product.sizes && product.sizes.length === 1 ? product.sizes[0] : '',
      option: '',
      quantity: 1,
      back: false
    };
    const article = el('article', 'merch-card');
    article.id = product.id;

    const photo = el('div', 'merch-photo' + (product.frame === 'square' ? ' is-square' : product.frame === 'wide' ? ' is-wide' : ''));
    const shots = product.images[state.colour] || {};
    let front = null;
    let back = null;
    if (product.badge && !shots.front) {
      photo.classList.add('has-badge');
      photo.append(badgeArt(product));
    } else {
      front = el('img', 'is-front');
      front.width = 900;
      front.height = product.frame === 'square' ? 900 : product.frame === 'wide' ? 675 : 1200;
      photo.append(front);
      if (shots.back) {
        photo.classList.add('has-back');
        back = el('img', 'is-back');
        back.width = 900;
        back.height = 1200;
        photo.append(back);
      }
    }

    const body = el('div', 'merch-body');
    body.append(
      el('p', 'merch-kicker', product.category),
      el('h3', '', product.name),
      el('p', 'merch-price', ''),
      el('p', '', product.summary)
    );
    if (product.fulfilment) body.append(el('p', 'merch-fulfilment', product.fulfilment));

    if (product.preview) {
      body.querySelector('.merch-price').textContent = 'Coming soon';
      const soon = el('button', 'merch-buy', 'Coming soon');
      soon.type = 'button';
      soon.disabled = true;
      body.append(soon, el('p', 'merch-fit', 'Coming soon. This item cannot be purchased.'));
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
        const button = el('button', '', product.sizeLabels && product.sizeLabels[size] ? product.sizeLabels[size] : size);
        button.type = 'button';
        button.dataset.size = size;
        button.setAttribute('aria-pressed', state.size === size ? 'true' : 'false');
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
      const legend = el('legend', '', product.id === 'mug' ? 'Size' : 'Option');
      const row = el('div', 'merch-options');
      row.setAttribute('role', 'group');
      row.setAttribute('aria-label', product.name + ' option');
      product.options.forEach((option) => {
        const button = el('button', '', option.name);
        button.type = 'button';
        button.dataset.option = option.id;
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

    const buyButton = el('button', 'merch-buy', 'Add to cart');
    buyButton.type = 'button';
    const status = el('p', 'merch-status');
    status.setAttribute('role', 'status');
    const fit = el('p', 'merch-fit', note);

    product.colours.forEach((id) => {
      const colour = colours.get(id) || {id: id, name: id, swatch: '#2B2D31'};
      const button = document.createElement('button');
      button.type = 'button';
      button.title = colour.name;
      button.setAttribute('aria-label', colour.name);
      button.style.background = colour.swatch;
      button.addEventListener('click', () => {
        state.colour = id;
        paint();
      });
      swatches.append(button);
    });

    function ready() {
      if (product.sizes && !state.size) return false;
      if (product.options && !state.option) return false;
      return true;
    }

    function paint() {
      const current = product.images[state.colour] || {};
      const name = colourName(state.colour);
      if (front) {
        front.src = current.front || '';
        front.alt = product.name + ' in ' + name + (back ? ', front' : '');
      }
      if (back) {
        back.src = current.back || current.front || '';
        back.alt = product.name + ' in ' + name + ', back';
      }
      swatches.querySelectorAll('button').forEach((button) => {
        button.setAttribute('aria-pressed', button.getAttribute('aria-label') === name ? 'true' : 'false');
      });
      colourLegend.textContent = 'Colour · ' + name;
      const cents = product.options
        ? (state.option ? priceOf(product, state.option) : product.options[0].priceCents)
        : product.priceCents;
      body.querySelector('.merch-price').textContent = aud(cents);
      const canAdd = enabled && ready();
      if (!enabled) buyButton.textContent = 'Coming soon';
      else if (!ready()) buyButton.textContent = product.sizes ? 'Choose a size' : 'Choose an option';
      else buyButton.textContent = 'Add to cart';
      buyButton.disabled = !enabled;
      buyButton.classList.toggle('is-ready', canAdd);
      buyButton.setAttribute('aria-disabled', canAdd ? 'false' : 'true');
    }

    buyButton.addEventListener('click', () => {
      if (product.sizes && !state.size) {
        status.textContent = 'Choose a size.';
        return;
      }
      if (product.options && !state.option) {
        status.textContent = 'Choose an option.';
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
    if (sizeField) body.append(sizeField);
    if (optionField) body.append(optionField);
    if (enabled) body.append(qtyLabel);
    if (back) body.append(views);
    body.append(buyButton, status, fit);
    article.append(photo, body);
    paint();
    return article;
  }

  for (const product of window.MERCH_PRODUCTS) {
    root.append(card(product));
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
