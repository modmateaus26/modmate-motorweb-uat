'use strict';

const api = '/api/marketplace';
const search = document.getElementById('search');
const listings = document.getElementById('listings');
const listingStatus = document.getElementById('listing-status');
const sellerStatus = document.getElementById('seller-status');
const sellerResult = document.getElementById('seller-result');
const listingForm = document.getElementById('listing-form');
const more = document.getElementById('more');
const money = new Intl.NumberFormat('en-AU', { style: 'currency', currency: 'AUD' });
let page = 0;
let viewRequest = 0;

function node(tag, text, className) {
  const element = document.createElement(tag);
  if (text) element.textContent = text;
  if (className) element.className = className;
  return element;
}

async function request(url, options) {
  const response = await fetch(url, options);
  const payload = await response.json();
  if (!response.ok) throw new Error(payload.error || 'The marketplace could not complete that request.');
  return payload;
}

function photoUrl(listing, index) {
  return api + '/photo/' + encodeURIComponent(listing.id) + '/' + index;
}

function button(text, handler, className) {
  const control = node('button', text, className);
  control.type = 'button';
  control.addEventListener('click', () => handler(control));
  return control;
}

async function showContact(listing, control) {
  control.disabled = true;
  try {
    const contact = await request(api + '?contact=' + encodeURIComponent(listing.id));
    const address = node('a', contact.contact);
    if (contact.contact_type === 'phone') {
      address.href = 'tel:' + contact.contact;
    } else {
      const [local, host] = contact.contact.split('@');
      address.href = 'mailto:' + encodeURIComponent(local) + '@' + host;
    }
    control.replaceWith(address);
    address.focus();
  } catch (error) {
    control.disabled = false;
    listingStatus.textContent = error.message;
  }
}

function render(listing, mode) {
  const card = node('article', '', 'card');
  const photo = node('img');
  photo.src = photoUrl(listing, 0);
  photo.alt = listing.title;
  photo.loading = 'lazy';
  card.append(photo);
  const detail = node('div', '', 'card-body');
  detail.append(
    node('h3', listing.title),
    node('p', money.format(listing.price_cents / 100), 'price'),
    node('p', listing.condition + ' · ' + listing.suburb + ', ' + listing.state, 'card-subtitle'),
    node('p', 'Fits: ' + listing.fitment, 'card-subtitle'),
    node('p', listing.description)
  );
  if (listing.photos > 1) {
    const photos = node('div', '', 'photos');
    for (let index = 0; index < listing.photos; index += 1) {
      const link = node('a', 'Photo ' + (index + 1));
      link.href = photoUrl(listing, index);
      link.target = '_blank';
      link.rel = 'noopener';
      photos.append(link);
    }
    detail.append(photos);
  }
  const actions = node('div', '', 'actions');
  if (mode === 'public') {
    actions.append(button('Contact seller', control => showContact(listing, control)));
  } else if (mode === 'review') {
    actions.append(button('Approve', control => change(listing, 'approve', control)));
    actions.append(button('Reject', control => change(listing, 'reject', control), 'secondary'));
  } else {
    detail.append(node('p', {
      pending: 'Awaiting review', published: 'For sale', sold: 'Sold', rejected: 'Declined',
    }[listing.status], 'card-subtitle'));
    if (listing.status === 'published') {
      actions.append(button('Mark sold', control => change(listing, 'sold', control)));
    }
    actions.append(button('Remove listing', control => {
      if (window.confirm('Remove this listing and its photos?')) change(listing, 'remove', control);
    }, 'secondary'));
  }
  detail.append(actions);
  card.append(detail);
  return card;
}

async function refresh(add = false) {
  const params = new URLSearchParams(new FormData(search));
  params.set('page', String(page));
  const pending = ++viewRequest;
  try {
    const data = await request(api + '?' + params);
    if (pending !== viewRequest) return;
    if (!add) listings.replaceChildren();
    listings.append(...data.listings.map(listing => render(listing, 'public')));
    more.hidden = !data.more;
    listingStatus.textContent = listings.childElementCount ? '' : 'No parts match your search yet.';
    listingForm.hidden = !data.can_sell;
    document.getElementById('sign-in').hidden = data.signed_in;
    document.getElementById('build-access').hidden = !data.signed_in || data.can_sell;
    sellerStatus.textContent = data.can_sell
      ? 'Submit your part for review. Buyers will then be able to contact you directly.'
      : 'Selling is included with the one-off A$5 Unlimited Build purchase.';
    const mine = document.getElementById('mine');
    mine.replaceChildren(...data.mine.map(listing => render(listing, 'mine')));
    document.getElementById('my-listings').hidden = !data.mine.length;
    const review = document.getElementById('review');
    review.replaceChildren(...(data.review || []).map(listing => render(listing, 'review')));
    document.getElementById('review-panel').hidden = !data.review?.length;
  } catch (error) {
    if (pending === viewRequest) listingStatus.textContent = error.message || 'The marketplace is unavailable.';
  }
}

function mutate(data) {
  return request(api, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
}

async function change(listing, action, control) {
  control.disabled = true;
  try {
    await mutate({ id: listing.id, action });
    sellerResult.textContent = 'Listing updated.';
    page = 0;
    await refresh();
  } catch (error) {
    sellerResult.textContent = error.message;
    control.disabled = false;
  }
}

async function preparePhoto(file) {
  if (!['image/jpeg', 'image/png', 'image/webp'].includes(file.type) || file.size > 15_000_000) {
    throw new Error('Choose JPEG, PNG or WebP photos under 15 MB.');
  }
  const bitmap = await createImageBitmap(file);
  const canvas = document.createElement('canvas');
  try {
    const scale = Math.min(1, 1050 / Math.max(bitmap.width, bitmap.height));
    canvas.width = Math.max(1, Math.round(bitmap.width * scale));
    canvas.height = Math.max(1, Math.round(bitmap.height * scale));
    canvas.getContext('2d').drawImage(bitmap, 0, 0, canvas.width, canvas.height);
    return canvas.toDataURL('image/jpeg', .78).split(',')[1];
  } finally {
    bitmap.close();
  }
}

listingForm.addEventListener('submit', async event => {
  event.preventDefault();
  const form = new FormData(listingForm);
  const files = form.getAll('photos').filter(file => file.size);
  const submit = listingForm.querySelector('button[type=submit]');
  if (!files.length || files.length > 3) {
    sellerResult.textContent = 'Choose one to three photos.';
    return;
  }
  submit.disabled = true;
  try {
    const data = Object.fromEntries(form);
    data.photos = await Promise.all(files.map(preparePhoto));
    data.share_contact = form.get('share_contact') === 'on';
    data.action = 'list';
    await mutate(data);
    listingForm.reset();
    sellerResult.textContent = 'Listing submitted for review.';
    page = 0;
    await refresh();
  } catch (error) {
    sellerResult.textContent = error.message;
  } finally {
    submit.disabled = false;
  }
});

search.addEventListener('submit', event => {
  event.preventDefault();
  page = 0;
  refresh();
});
more.addEventListener('click', async () => {
  more.disabled = true;
  page += 1;
  await refresh(true);
  more.disabled = false;
});
refresh();
