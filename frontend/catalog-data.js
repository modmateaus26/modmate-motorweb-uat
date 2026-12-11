/* Loads the split catalogue (frontend/catalog/index.json and its part files). */
(function () {
  const PAGE_SIZE = 24;

  function url(base, file) {
    return (base || '') + 'catalog/' + String(file || '').replace(/^\//, '');
  }

  async function getJson(href) {
    const response = await fetch(href);
    if (!response.ok) throw new Error('Could not load ' + href);
    return response.json();
  }

  async function loadIndex(base) {
    return getJson(url(base, 'index.json'));
  }

  async function loadParts(base, file) {
    const data = await getJson(url(base, file));
    if (Array.isArray(data)) return data;
    return Array.isArray(data.parts) ? data.parts : [];
  }

  window.stbCatalogData = { PAGE_SIZE, url, getJson, loadIndex, loadParts };
})();
