/* Retailer search links. trackingTemplate stays empty until Commission Factory
   tracking is switched on. Placeholders: {url} (already-encoded destination),
   {advertiserId}. An empty template sends shoppers straight to the retailer. */
const AFFILIATE_CONFIG = {
  disclosure: 'ShopTheBuild may earn a commission from some links.',
  trackingTemplate: '',
  retailers: [
    {key:'supercheap', name:'Supercheap Auto', advertiserId:'89312', searchUrl:'https://www.supercheapauto.com.au/search?q={query}'},
    {key:'autobarn', name:'Autobarn', advertiserId:'89095', searchUrl:'https://www.autobarn.com.au/search?q={query}'},
    {key:'superspares', name:'Superspares', advertiserId:'91078', searchUrl:'https://www.superspares.com.au/?rf=kw&kw={query}'},
    {key:'superstore', name:'Automotive Superstore', advertiserId:'50429', searchUrl:'https://www.automotivesuperstore.com.au/catalogsearch/result/?q={query}'}
  ]
};

function affiliateWrap(url, advertiserId){
  const template = String(AFFILIATE_CONFIG.trackingTemplate || '').trim();
  if (!template) return url;
  return template.replaceAll('{url}', encodeURIComponent(url)).replaceAll('{advertiserId}', advertiserId || '');
}

function retailerSearchLinks(query){
  const encoded = encodeURIComponent(query);
  return AFFILIATE_CONFIG.retailers.map(retailer => ({
    name: retailer.name,
    href: affiliateWrap(retailer.searchUrl.replace('{query}', encoded), retailer.advertiserId)
  }));
}

window.AFFILIATE_CONFIG = AFFILIATE_CONFIG;
window.affiliateWrap = affiliateWrap;
window.retailerSearchLinks = retailerSearchLinks;
