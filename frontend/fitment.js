// Maker-listed applications are a starting point. Confirm VIN, body style, market, brakes and approval before ordering.
const FITMENT_CATALOG={
 'Audi|S3|2017–2020':{
  variants:['Sportback','Sedan'],
  wheels:[
   {brand:'RAYS / VOLK Racing',name:'RAYS S-01',size:'19×8J ET46 · 5×112',diameter:19,finish:'SK',colour:'#a4adb4',url:'https://www.rayswheels.co.jp/en/products/brand/detail/252',variants:['Sportback','Sedan'],years:[2017,2018,2019,2020]},
   {brand:'RAYS / VOLK Racing',name:'RAYS VOUGE SE',size:'20×8.5J ET45 · 5×112',diameter:20,finish:'BOJ',colour:'#34383c',url:'https://www.rayswheels.co.jp/en/products/brand/detail/265',variants:['Sportback','Sedan'],years:[2017,2018,2019,2020]}
  ],
  kits:[
   {brand:'Maxton Design',name:'Front splitter V.2 · S3 8V facelift Sportback',type:'Front lip / bumper',url:'https://maxtondesign.com/products/front-splitter-v-2-compatible-with-audi-s3-a3-s-line-sportback-8v-facelift',variants:['Sportback'],years:[2017,2018,2019,2020]},
   {brand:'Maxton Design',name:'Front splitter V.2 · S3 8V facelift Sedan',type:'Front lip / bumper',url:'https://maxtondesign.com/products/front-splitter-v-2-compatible-with-audi-s3-a3-s-line-8v-facelift-sedan',variants:['Sedan'],years:[2017,2018,2019,2020]}
  ],
  exhausts:[
   {brand:'Milltek Sport',name:'SSXAU549 · resonated Sportback non-GPF',layout:'quad',url:'https://www.millteksport.com/Audi_S3_8V8V2_Sportback_Non_GPF_NonValved_Resonated_Quieter_CatBack_Race_Exhaust_System_with_Quad_Oval_Cerakote_Black_Trims--product--4093.html?lp=151',variants:['Sportback'],emissions:'non-gpf',years:[2017,2018],note:'Only for the non-GPF Sportback application listed by Milltek.'}
  ],
  performance:[
   {brand:'APR',name:'ECU upgrade · EA888 Gen 3 IS38',category:'tune',engineFamilies:['EA888 Gen 3 IS38'],url:'https://www.goapr.com/platform/audi/s3/2018/products/software/ecu_upgrade/',years:[2017,2018,2019,2020]},
   {brand:'Eventuri',name:'Audi 8V S3 intake',category:'intake',url:'https://www.eventuri.net/product/audi-8v-s3/',years:[2017,2018,2019,2020]}
  ]
 },
 'Honda|Civic Type R FK8|2017–2021':{
  variants:['Hatchback'],
  wheels:[
   {brand:'RAYS / VOLK Racing',name:'VOLK TE37 SAGA S-plus',size:'18×9J ET50 · 5×120',diameter:18,finish:'MM',colour:'#787b78',url:'https://www.rayswheels.co.jp/en/products/brand/detail/120',variants:['Hatchback'],years:[2017,2018,2019,2020,2021]},
   {brand:'RAYS / VOLK Racing',name:'RAYS 57NR',size:'18×9.5J ET45 · 5×120',diameter:18,finish:'JPJ',colour:'#535457',url:'https://www.rayswheels.co.jp/en/products/brand/detail/180',variants:['Hatchback'],years:[2017,2018,2019,2020,2021]}
  ],
  kits:[
   {brand:'Maxton Design',name:'Type R Mk10 / facelift canards',type:'Front lip / bumper',url:'https://maxtondesign.com/products/canards-compatible-with-honda-civic-type-r-mk10-mk10-facelift',variants:['Hatchback'],years:[2017,2018,2019,2020,2021]}
  ],
  exhausts:[
   {brand:'HKS',name:'Hi-Power SPEC-L II · FK8',layout:'dual',url:'https://www.hks-power.co.jp/en/product_db/muffler/db/21617',variants:['Hatchback'],years:[2017,2018,2019,2020,2021],note:'Check build date and hanger requirements in HKS application notes.'}
  ],
  performance:[]
 }
};
// Product fitment must never use the fuzzy vehicle identity year tolerance.
function fitmentSpan(yearKey) {
  const nums = String(yearKey || '').match(/\d{4}/g);
  if (!nums || !nums.length) return null;
  const start = Number(nums[0]);
  const end = nums[1] ? Number(nums[1]) : (/[–—-]\s*$/.test(String(yearKey)) ? 9999 : start);
  return { start: Math.min(start, end), end: Math.max(start, end) };
}
window.fitmentForVehicle = function (makeName, modelName, yearKey, buildYear, identity) {
  const entry = FITMENT_CATALOG[[makeName, modelName, yearKey].join('|')];
  const span = fitmentSpan(yearKey);
  if (!entry || !span) return null;
  if (buildYear != null && (!['string','number'].includes(typeof buildYear) || !/^[0-9]{4}$/.test(String(buildYear)))) return null;
  const norm = v => String(v || '').trim().toLowerCase();
  const supportedBody = !identity?.body || entry.variants.map(norm).includes(norm(identity.body));
  if (identity?.variant && norm(identity.variant) !== norm(modelName)) return null;
  const year = buildYear == null ? null : Number(buildYear);
  if (year !== null && (!Number.isInteger(year) || year < span.start || year > span.end)) return null;
  const keep = list => (list || []).filter(item => {
    if (!supportedBody) return false;
    {
      const body = norm(identity?.body);
      if (Array.isArray(item.variants) && item.variants.length && !item.variants.map(norm).includes(body)) return false;
      if (Array.isArray(item.engineFamilies) && !item.engineFamilies.map(norm).includes(norm(identity?.engineFamily))) return false;
    }
    if (item.emissions && String(identity?.emissions || '').toLowerCase() !== item.emissions) return false;
    if (!Array.isArray(item.years) || !item.years.length) return false;
    if (year !== null) return item.years.includes(year);
    // Range-only plans cannot establish an exact product application.
    return false;
  });
  return { ...entry, wheels: keep(entry.wheels), kits: keep(entry.kits), exhausts: keep(entry.exhausts), performance: keep(entry.performance) };
};
