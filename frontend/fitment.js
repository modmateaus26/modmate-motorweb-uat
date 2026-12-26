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
   {brand:'Milltek Sport',name:'SSXAU549 · resonated Sportback non-GPF',layout:'quad',url:'https://www.millteksport.com/Audi_S3_8V8V2_Sportback_Non_GPF_NonValved_Resonated_Quieter_CatBack_Race_Exhaust_System_with_Quad_Oval_Cerakote_Black_Trims--product--4093.html?lp=151',variants:['Sportback'],years:[2017,2018],note:'Only for the non-GPF Sportback application listed by Milltek.'}
  ],
  performance:[
   {brand:'APR',name:'ECU upgrade · EA888 Gen 3 IS38',category:'tune',url:'https://www.goapr.com/platform/audi/s3/2018/products/software/ecu_upgrade/',years:[2017,2018,2019,2020]},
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
const FITMENT_YEAR_PAD = 25;
function fitmentSpan(yearKey) {
  const nums = String(yearKey || '').match(/\d{4}/g);
  if (!nums || !nums.length) return null;
  const start = Number(nums[0]);
  const open = nums.length === 1 && /[–—-]\s*$/.test(String(yearKey));
  const end = nums[1] ? Number(nums[1]) : (open ? 9999 : start);
  return { start: Math.min(start, end), end: Math.max(start, end) };
}
function fitmentCovers(listed, buildYear) {
  if (buildYear == null || !listed || !listed.length) return true;
  const start = Math.min(...listed);
  const end = Math.max(...listed);
  return buildYear >= start - FITMENT_YEAR_PAD && buildYear <= end + FITMENT_YEAR_PAD;
}
window.fitmentForVehicle = function (makeName, modelName, yearKey, buildYear) {
  const exact = FITMENT_CATALOG[[makeName, modelName, yearKey].join('|')];
  const source = exact || Object.keys(FITMENT_CATALOG).map(key => {
    const parts = key.split('|');
    if (parts[0] !== makeName || parts[1] !== modelName) return null;
    const span = fitmentSpan(parts[2]);
    if (!span) return null;
    const year = Number(buildYear);
    if (!Number.isFinite(year)) return null;
    if (year < span.start - FITMENT_YEAR_PAD || year > span.end + FITMENT_YEAR_PAD) return null;
    const distance = year >= span.start && year <= span.end ? 0 : (year < span.start ? span.start - year : year - span.end);
    return { key, distance };
  }).filter(Boolean).sort((a, b) => a.distance - b.distance)[0];
  const entry = exact || (source && FITMENT_CATALOG[source.key]);
  if (!entry || buildYear == null) return entry || null;
  const keep = list => (list || []).filter(item => fitmentCovers(item.years, Number(buildYear)));
  return { ...entry, wheels: keep(entry.wheels), kits: keep(entry.kits), exhausts: keep(entry.exhausts), performance: keep(entry.performance) };
};
