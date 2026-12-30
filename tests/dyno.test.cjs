const test=require('node:test');const assert=require('node:assert/strict');const {model,gainRange,HP,RAD}=require('../frontend/dyno.js');
const approx=(a,b)=>assert.ok(Math.abs(a-b)<1e-8,`${a} != ${b}`);
test('factory power normalization and torque consistency',()=>{for(const profile of ['na','turbo','diesel']){const m=model({kw:180,profile});approx(m.stock,180);approx(m.modified,180);for(const r of m.rows)approx(r.base,r.nm*r.rpm/RAD);}});
test('strongest range rather than sum',()=>{const mods=[{g:'0–5%'},{g:'+10–25%'},{g:'+20–23%'},{g:'No direct HP'}];assert.deepEqual(gainRange(mods),[10,25]);const m=model({kw:200,mods});approx(m.lowPeak,220);approx(m.highPeak,250);approx(m.modified,235);});
test('loss scenario and power unit conversion',()=>{const m=model({kw:200,manual:-10,loss:20,maxRpm:6000});approx(m.stock,160);approx(m.modified,144);approx((m.modified-m.stock)*HP,-16*HP);assert.equal(m.rows.at(-1).rpm,6000);});
test('missing and invalid inputs fail closed',()=>{for(const x of [{kw:null},{kw:0},{kw:Infinity},{kw:200,loss:51},{kw:200,manual:NaN},{kw:200,manual:-51},{kw:200,maxRpm:1000}])assert.equal(model(x),null);});
test('no claimed gains from supporting mods',()=>{assert.deepEqual(gainRange([{g:'Faster shifts'},{g:'Cooling'}]),[0,0]);});
test('curves and range are finite and ordered',()=>{const m=model({kw:200,mods:[{g:'10–25%'}]});assert.equal(m.rows.length,61);for(const r of m.rows){assert.ok(r.low<=r.modified&&r.modified<=r.high);assert.ok(Object.values(r).every(Number.isFinite));}});

test('RPM zone changes can produce low end losses and high end gains',()=>{const m=model({kw:200,zones:[-20,0,30]});approx(m.rows[0].modified,m.rows[0].base*.8);approx(m.rows[30].modified,m.rows[30].base);approx(m.rows[60].modified,m.rows[60].base*1.3);for(const r of m.rows){approx(r.modified,r.modifiedNm*r.rpm/RAD);approx(r.low,r.high)}});
test('custom RPM ranges cannot be mixed with flat changes or invalid zones',()=>{for(const zones of [[1,2],[1,2,101],[1,NaN,2],[1,-51,2]])assert.equal(model({kw:200,zones}),null);assert.equal(model({kw:200,zones:[1,2,3],manual:2}),null);});
test('zone changes preserve baseline and allow different peak power RPM',()=>{const m=model({kw:200,profile:'na',zones:[50,60,-40]});approx(m.stock,200);assert.notEqual(m.modifiedRpm,m.stockRpm);assert.ok(m.modifiedRpm>=1000&&m.modifiedRpm<=m.end)});
