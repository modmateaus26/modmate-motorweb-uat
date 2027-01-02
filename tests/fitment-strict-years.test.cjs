const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const ctx = {window:{}};
vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname,'../frontend/fitment.js'),'utf8'),ctx);
const f=ctx.window.fitmentForVehicle;
assert.equal(f('Audi','S3','2017–2020',2006),null);
assert.equal(f('Audi','S3','2017–2020',2017,{body:'Sportback',emissions:'non-gpf'}).exhausts.length,1);
assert.equal(f('Audi','S3','2017–2020',2020).exhausts.length,0);
assert.equal(f('Audi','S3','2017–2020',null).exhausts.length,0);
assert.equal(f('Audi','RS3','2017–2020',2018),null);
assert.equal(f('Audi','S3','2017–2020',2017).exhausts.length,0);
assert.equal(f('Audi','S3','2017–2020',2017,{body:'Sedan',emissions:'non-gpf'}).exhausts.length,0);
assert.equal(f('Audi','S3','2017–2020',2017,{body:'Sportback'}).exhausts.length,0);
assert.equal(f('Audi','S3','2017–2020',2017,{body:'Sportback',emissions:'gpf'}).exhausts.length,0);
assert.equal(f('Audi','S3','2017–2020',2018,{}).performance.some(p=>p.category==='tune'),false);
assert.equal(f('Audi','S3','2017–2020',2018,{engineFamily:'EA888 Gen 3 IS38'}).performance.some(p=>p.category==='tune'),true);
assert.equal(f('Honda','Civic Type R FK8','2017–2021',2019).wheels.length,0);
for (const y of [null, undefined]) {
  const range=f('Audi','S3','2017–2020',y,{body:'Sedan'});
  for (const list of ['wheels','kits','performance','exhausts']) assert.equal(range[list].length,0);
}
for (const bad of ['2018.0','2.018e3',[2018],2018.5]) assert.equal(f('Audi','S3','2017–2020',bad), null);
assert.equal(f('Audi','S3','2017–2020',2018,{variant:'RS3'}),null);
assert.equal(f('Audi','S3','2017–2020',2018,{body:'Ute'}).performance.length,0);
console.log('Fitment year regression checks passed');
