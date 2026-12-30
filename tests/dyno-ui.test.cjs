/* DOM-controller integration regression. No real browser or live network required. */
const {test}=require('node:test');
const assert=require('node:assert/strict');
const vm=require('node:vm');
const fs=require('node:fs');
const path=require('node:path');
const html=fs.readFileSync(path.join(__dirname,'../frontend/index.html'),'utf8');
const code=fs.readFileSync(path.join(__dirname,'../frontend/dyno.js'),'utf8');
function makeUi(){
  const ids=[...html.matchAll(/id="(dyno[^"]*)"/g)].map(m=>m[1]);
  assert.equal(new Set(ids).size,ids.length,'unique dyno identifiers');
  class Element{
    constructor(){this.value='';this.validity={badInput:false};this.hidden=false;this.children=[];this.style={};this.attributes={};this.textContent='';this.disabled=false;}
    replaceChildren(...children){this.children=children;}
    append(...children){this.children.push(...children);}
    setAttribute(k,v){this.attributes[k]=v;}
    getBoundingClientRect(){return {width:300,height:255,left:0};}
    getContext(){return new Proxy({}, {get:(o,k)=>k in o?o[k]:(()=>{}),set:(o,k,v)=>(o[k]=v,true)});}
  }
  const els=Object.fromEntries(ids.map(id=>[id,new Element()]));
  for(const id of ['dynoLoss','dynoLow','dynoMid','dynoHigh'])els[id].value='0';els.dynoMode.value='planner';els.dynoUnit.value='kw';
  const frames=new Map();let frame=0;
  const document={getElementById:id=>els[id]||null,createElement:()=>new Element(),createTextNode:s=>s};
  const window={document,devicePixelRatio:2,requestAnimationFrame:fn=>{frames.set(++frame,fn);return frame;},cancelAnimationFrame:id=>frames.delete(id),matchMedia:()=>({matches:false})};
  vm.runInNewContext(code,{window,Number,Math,Array,String,Blob,URL});
  function step(now){const queued=[...frames.values()];frames.clear();queued.forEach(fn=>fn(now));}
  const vehicle={key:'S3',name:'2018 Audi S3',kw:200,profile:'turbo',mods:[{g:'+10–25%'}],fitted:'A$2,000',cost:2000};
  const input=(id,v)=>{els[id].value=String(v);els[id].oninput({target:els[id]});};
  const select=(id,v)=>{els[id].value=v;els[id].onchange({target:els[id]});};
  return {els,window,vehicle,input,select,step};
}
test('planner, custom zones, saved graph, new vehicle and invalid baseline',()=>{
  const {els,window,vehicle,input,select}=makeUi();
  window.shopUpdateDyno(vehicle);
  assert.equal(els.dynoOutput.hidden,false);
  assert.match(els.dynoStock.textContent,/200 kW/);
  assert.match(els.dynoModified.textContent,/235 kW/);
  assert.match(els.dynoValue.textContent,/estimated hp gained/);
  els.dynoSave.onclick();assert.equal(els.dynoSaved.children.length,1);
  assert.equal(els.dynoSavedLegend.children.length,1);
  select('dynoMode','zones');assert.equal(els.dynoZoneControls.hidden,false);
  input('dynoLow',-20);input('dynoHigh',30);
  input('dynoRpmCursor',0);assert.match(els.dynoReadout.textContent,/−|-\d/);
  input('dynoRpmCursor',60);assert.match(els.dynoReadout.textContent,/\+/);
  assert.equal(els.dynoValue.textContent,'Not available');
  select('dynoUnit','nm');assert.match(els.dynoReadout.textContent,/Nm/);
  input('dynoLoss',20);assert.equal(els.dynoSavedLegend.children.length,0);
  input('dynoLoss',0);assert.equal(els.dynoSavedLegend.children.length,1);
  window.shopUpdateDyno({...vehicle,key:'unknown',name:'Unknown',kw:null,mods:[]});
  assert.equal(els.dynoOutput.hidden,true);assert.equal(els.dynoMode.value,'planner');
  input('dynoBase',180);assert.equal(els.dynoOutput.hidden,false);assert.match(els.dynoBaseline.textContent,/User-entered/);
  assert.match(els.dynoModified.textContent,/180 kW/);
  input('dynoLoss',51);assert.equal(els.dynoOutput.hidden,true);
});
test('animated pull finishes; invalid input cancels the current animation',()=>{
  const {els,window,vehicle,input,step}=makeUi();
  window.shopUpdateDyno(vehicle);els.dynoRun.onclick();assert.equal(els.dynoRun.disabled,true);
  step(0);step(1200);assert.ok(Number(els.dynoRpmCursor.value)>0);
  step(2400);assert.equal(els.dynoRun.disabled,false);assert.equal(Number(els.dynoRpmCursor.value),60);
  els.dynoRun.onclick();input('dynoLoss',51);assert.equal(els.dynoOutput.hidden,true);
  step(5000);assert.equal(els.dynoRun.disabled,false);
});
