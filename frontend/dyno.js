/* ShopTheBuild — indicative dyno model, not measured or calibrated data. */
(function(root){
'use strict';
const HP=1.34102209, RAD=9549.2966;
const profiles={
  na:{rpm:7000,shape:[.34,.48,.65,.82,.94,1,.85]},
  turbo:{rpm:6500,shape:[.24,.55,.88,1,.98,.92,.76]},
  diesel:{rpm:4500,shape:[.40,.80,1,.98,.90,.76,.54]}
};
function gainRange(mods){
  const ranges=(mods||[]).map(m=>{const x=String(m.g||'').match(/(\d+(?:\.\d+)?)\s*[–-]\s*(\d+(?:\.\d+)?)%/);return x?[+x[1],+x[2]]:null;}).filter(x=>x&&x[0]<=x[1]&&x[1]<=100);
  return ranges.sort((a,b)=>b[1]-a[1]||b[0]-a[0])[0]||[0,0];
}
const validChange=x=>Number.isFinite(x)&&x>=-50&&x<=100;
function zoneChange(zones, fraction){
  const [low,mid,high]=zones;
  return fraction<=.5 ? low+(mid-low)*fraction*2 : mid+(high-mid)*(fraction-.5)*2;
}
function model({kw,profile='na',mods=[],manual=null,zones=null,loss=0,maxRpm}){
  if(!Number.isFinite(kw)||kw<1||kw>2000)return null;
  const p=profiles[profile]||profiles.na, end=maxRpm===undefined?p.rpm:maxRpm;
  if(!Number.isFinite(end)||end<2500||end>12000||!Number.isFinite(loss)||loss<0||loss>50) return null;
  if(manual!==null&&!validChange(manual))return null;
  if(zones!==null&&(!Array.isArray(zones)||zones.length!==3||!zones.every(validChange)||manual!==null))return null;
  const [low,high]=zones!==null?[Math.min(...zones),Math.max(...zones)]:manual===null?gainRange(mods):[manual,manual];
  const middle=(low+high)/2, start=1000, step=(end-start)/(p.shape.length-1), torque=p.shape;
  // Normalize power so the highest sampled engine power equals the supplied peak.
  const points=Array.from({length:61},(_,i)=>{
    const rpm=start+(end-start)*i/60, pos=(rpm-start)/step, a=Math.min(5,Math.floor(pos)), mix=pos-a;
    return {rpm,shape:torque[a]+(torque[a+1]-torque[a])*mix};
  });
  const scale=kw/Math.max(...points.map(x=>x.rpm*x.shape/RAD)), factor=1-loss/100;
  const rows=points.map(({rpm,shape})=>{
    const nm=shape*scale*factor, base=nm*rpm/RAD;
    const change=zones===null?middle:zoneChange(zones,(rpm-start)/(end-start));
    const lower=zones===null?low:change, upper=zones===null?high:change;
    return {rpm,base,modified:base*(1+change/100),low:base*(1+lower/100),high:base*(1+upper/100),nm,modifiedNm:nm*(1+change/100),lowNm:nm*(1+lower/100),highNm:nm*(1+upper/100),change};
  });
  const peak=key=>Math.max(...rows.map(x=>x[key]));
  const peakRpm=key=>rows.reduce((a,b)=>b[key]>a[key]?b:a).rpm;
  return {rows,low,high,middle,stock:peak('base'),modified:peak('modified'),lowPeak:peak('low'),highPeak:peak('high'),stockNm:peak('nm'),modifiedNm:peak('modifiedNm'),stockRpm:peakRpm('base'),modifiedRpm:peakRpm('modified'),end,loss,kw,profile};
}
function formatCsv(m){
  return ['Simulated RPM,Stock kW,Modified kW,Stock Nm,Modified Nm,Assumed change percent,Assumed drivetrain loss percent',
    ...m.rows.map(r=>[r.rpm,r.base,r.modified,r.nm,r.modifiedNm,r.change,m.loss].map(v=>v.toFixed(3)).join(','))].join('\n')+'\n';
}
const api={model,gainRange,zoneChange,formatCsv,HP,RAD};
if(typeof module==='object'&&module.exports)module.exports=api;
if(!root.document)return;
let current=null, latest=null, unit='kw', saved=[], serial=0, frame=0, progress=1, marker=0;
const $=id=>root.document.getElementById(id);
const fmt=(x,d=0)=>Number(x).toLocaleString('en-AU',{maximumFractionDigits:d,minimumFractionDigits:d});
const signed=x=>(x>0?'+':'')+fmt(x,1);
const colors=['#4be1ff','#ff9466','#d7abff','#ffd966'];
function readNumber(id){const el=$(id);return el.validity.badInput?NaN:el.value.trim()===''?null:Number(el.value);}
function compatible(s,m){return s.key===current.key&&s.model.kw===m.kw&&s.model.profile===m.profile&&s.model.end===m.end&&s.model.loss===m.loss;}
function measurement(){return unit==='nm'?{stock:'nm',mod:'modifiedNm',low:'lowNm',high:'highNm',factor:1,label:'Nm'}:{stock:'base',mod:'modified',low:'low',high:'high',factor:unit==='hp'?HP:1,label:unit==='hp'?'hp':'kW'};}
function stopPull(){if(frame)root.cancelAnimationFrame(frame);frame=0;progress=1;$('dynoRun').disabled=false;$('dynoRun').textContent='Run dyno simulation';}
function inspect(index){
  if(!latest)return;
  marker=Math.max(0,Math.min(60,Math.round(index)));
  $('dynoRpmCursor').value=marker;
  const r=latest.rows[marker],k=measurement();
  $('dynoRpmCursor').setAttribute('aria-valuetext',fmt(r.rpm)+' RPM');
  $('dynoReadout').textContent=fmt(r.rpm)+' RPM · Stock '+fmt(r[k.stock]*k.factor,1)+' '+k.label+' · Modified '+fmt(r[k.mod]*k.factor,1)+' '+k.label+' · '+signed((r[k.mod]-r[k.stock])*k.factor)+' '+k.label;
}
function draw(m){
  const c=$('dynoCanvas'),rect=c.getBoundingClientRect();if(!rect.width)return;
  const w=rect.width,h=rect.height,dpr=Math.min(3,Math.max(1,root.devicePixelRatio||1));
  c.width=Math.round(w*dpr);c.height=Math.round(h*dpr);const g=c.getContext('2d');g.scale(dpr,dpr);
  const pad={l:w<340?37:48,r:12,t:23,b:40},W=w-pad.l-pad.r,H=h-pad.t-pad.b;
  if(W<=0||H<=0)return;
  const {stock,mod,low,high,factor,label}=measurement();
  const comparisons=saved.filter(s=>compatible(s,m));
  const max=Math.max(...m.rows.flatMap(r=>[r[stock],r[high],r[mod]]),...comparisons.flatMap(s=>s.model.rows.map(r=>r[mod])))*factor;
  const tick=Math.max(1,Math.ceil(max/5/10)*10),top=tick*5;
  const x=r=>pad.l+(r-1000)/(m.end-1000)*W,y=v=>pad.t+H-v*factor/top*H;
  g.font=(w<340?'10':'12')+'px system-ui';g.fillStyle='#d9dce0';g.strokeStyle='#41464d';g.lineWidth=1;
  for(let i=0;i<=5;i++){const yy=pad.t+H-i*H/5;g.beginPath();g.moveTo(pad.l,yy);g.lineTo(w-pad.r,yy);g.stroke();g.textAlign='right';g.fillText(fmt(i*tick),pad.l-5,yy+4);}
  const ticks=w<340?3:4;
  for(let i=0;i<=ticks;i++){const rpm=1000+(m.end-1000)*i/ticks;g.textAlign=i===0?'left':i===ticks?'right':'center';g.fillText(fmt(rpm),x(rpm),h-19);}
  function line(rows,key,color,dash=[]){g.beginPath();g.setLineDash(dash);g.strokeStyle=color;g.lineWidth=2.5;rows.forEach((r,i)=>i?g.lineTo(x(r.rpm),y(r[key])):g.moveTo(x(r.rpm),y(r[key])));g.stroke();g.setLineDash([]);}
  line(m.rows,stock,'#b8bec7',[6,5]);
  comparisons.forEach(s=>line(s.model.rows,mod,s.color,[3,4]));
  const visible=m.rows.slice(0,Math.max(1,Math.round(progress*60)+1));
  g.beginPath();visible.forEach((r,i)=>i?g.lineTo(x(r.rpm),y(r[high])):g.moveTo(x(r.rpm),y(r[high])));[...visible].reverse().forEach(r=>g.lineTo(x(r.rpm),y(r[low])));g.closePath();g.fillStyle='#c6ff0030';g.fill();
  line(visible,mod,'#c6ff00');
  const row=m.rows[marker];g.beginPath();g.strokeStyle='#ffffff80';g.lineWidth=1;g.moveTo(x(row.rpm),pad.t);g.lineTo(x(row.rpm),pad.t+H);g.stroke();g.beginPath();g.fillStyle='#c6ff00';g.arc(x(row.rpm),y(row[mod]),4,0,Math.PI*2);g.fill();
  g.fillStyle='#d9dce0';g.textAlign='left';g.fillText(label,4,12);g.textAlign='center';g.fillText('Engine RPM',pad.l+W/2,h-3);
}
function runPull(){
  if(!latest)return;stopPull();const m=latest;
  if(root.matchMedia&&root.matchMedia('(prefers-reduced-motion: reduce)').matches){inspect(60);draw(m);return;}
  $('dynoRun').disabled=true;$('dynoRun').textContent='Running simulated pull…';
  let start=null;
  function tick(now){if(start===null)start=now;progress=Math.min(1,(now-start)/2300);inspect(progress*60);draw(m);
    if(progress<1)frame=root.requestAnimationFrame(tick);else stopPull();}
  frame=root.requestAnimationFrame(tick);
}
function exportCsv(){
  if(!latest)return;
  const blob=new Blob([formatCsv(latest)],{type:'text/csv;charset=utf-8'});
  const link=root.document.createElement('a'),url=URL.createObjectURL(blob);link.href=url;link.download='ShopTheBuild-simulated-dyno.csv';link.hidden=true;
  root.document.body.append(link);link.click();link.remove();root.setTimeout(()=>URL.revokeObjectURL(url),10000);
}
function renderSaved(){
  const table=$('dynoSaved');table.replaceChildren();$('dynoSavedLegend').replaceChildren();
  saved.forEach(s=>{
    const li=root.document.createElement('li'),matches=latest&&compatible(s,latest);
    const tag=root.document.createElement('strong');tag.textContent=s.name;tag.style.color=s.color;li.append(tag,root.document.createTextNode(' · '+s.vehicle+' · '+fmt(s.model.stock)+' → '+fmt(s.model.modified)+' kW ('+signed(s.model.modified-s.model.stock)+' kW) · '+s.model.loss+'% loss · '+s.cost+(matches?'':' · Different baseline — not plotted')));
    const del=root.document.createElement('button');del.type='button';del.textContent='Remove';del.setAttribute('aria-label','Remove '+s.name);del.onclick=()=>{saved=saved.filter(x=>x!==s);renderSaved();if(latest)draw(latest);};li.append(del);table.append(li);
    if(matches){const label=root.document.createElement('span');label.textContent=s.name;label.style.color=s.color;label.className='dyno-saved-key';$('dynoSavedLegend').append(label);}
  });
  $('dynoClear').hidden=saved.length===0;
}
function update(){
  if(!current||!$('dynoPanel'))return;
  stopPull();
  const mode=$('dynoMode').value;
  $('dynoFlatControls').hidden=mode!=='flat';$('dynoZoneControls').hidden=mode!=='zones';
  const manualPower=readNumber('dynoBase'),manualGain=mode==='flat'?readNumber('dynoGain'):null;
  const zones=mode==='zones'?['dynoLow','dynoMid','dynoHigh'].map(readNumber):null,rpm=readNumber('dynoRpm'),loss=readNumber('dynoLoss');
  const kw=manualPower===null?current.kw:manualPower;
  const invalidMode=(mode==='flat'&&manualGain===null)||(zones!==null&&zones.some(x=>x===null||!validChange(x)));
  const m=invalidMode?null:model({kw,profile:current.profile,mods:current.mods,manual:manualGain,zones,loss:loss===null?NaN:loss,maxRpm:rpm===null?undefined:rpm});
  latest=m;
  $('dynoVehicle').textContent=current.name;
  $('dynoBaseline').textContent=manualPower!==null?'User-entered engine peak (not verified).':current.kw?'Indicative catalogue engine peak: '+fmt(current.kw)+' kW. Confirm exact engine / trim.':'No exact factory peak available. Enter a confirmed engine peak to model a scenario.';
  $('dynoOutput').hidden=!m;$('dynoEmpty').hidden=!!m;
  if(!m){$('dynoEmpty').textContent='Enter valid peak power (1–2000 kW), optional RPM limit (2500–12000), all selected change values (−50 to +100%) and drivetrain loss (0–50%).';return;}
  $('dynoStock').textContent=fmt(m.stock)+' kW · '+fmt(m.stock*HP)+' hp';
  $('dynoModified').textContent=fmt(m.modified)+' kW · '+fmt(m.modified*HP)+' hp';
  $('dynoDelta').textContent=signed(m.modified-m.stock)+' kW · '+signed((m.modified-m.stock)*HP)+' hp';
  $('dynoTorque').textContent=fmt(m.stockNm)+' → '+fmt(m.modifiedNm)+' Nm';
  $('dynoPeakRpm').textContent=fmt(m.stockRpm)+' → '+fmt(m.modifiedRpm)+' RPM';
  const plannerRange=mode==='planner'?gainRange(current.mods):null;
  $('dynoRange').textContent=mode==='zones'?'Your assumed RPM-zone changes: '+zones.map(x=>signed(x)+'%').join(' / ')+'.':mode==='flat'?'Your assumed net change: '+signed(m.middle)+'%.':plannerRange[0]===0&&plannerRange[1]===0?'No quantified power gain in selected upgrades. Stock curve retained; unknown effects are not estimated.':'Selected upgrade scenario: '+signed(m.low)+'% to '+signed(m.high)+'% (strongest listed range; not stacked).';
  $('dynoCost').textContent=current.fitted||'Quote required';
  const hp=(m.modified-m.stock)*HP;
  $('dynoValue').textContent=Number.isFinite(current.cost)&&current.cost>0&&hp>0&&mode==='planner'?'A$'+fmt(current.cost/hp,2)+' / estimated hp gained':'Not available';
  $('dynoBasis').textContent=loss?'Illustrative wheel-equivalent power and torque at engine RPM, assuming '+loss+'% uniform loss. Not measured wheel torque.':'Illustrative engine output; no drivetrain loss applied.';
  $('dynoCanvas').setAttribute('aria-label','Illustrative '+(unit==='nm'?'torque':'power')+' curve; stock '+fmt(m.stock)+' kW, modified '+fmt(m.modified)+' kW; '+$('dynoRange').textContent);
  inspect(marker);renderSaved();draw(m);
  $('dynoTable').replaceChildren(...m.rows.filter((_,i)=>i%10===0).map(r=>{const tr=root.document.createElement('tr');[fmt(r.rpm),fmt(r.base,1),fmt(r.modified,1),fmt(r.nm,1),fmt(r.modifiedNm,1)].forEach(v=>{const td=root.document.createElement('td');td.textContent=v;tr.append(td)});return tr;}));
  $('dynoSave').onclick=()=>{
    if(saved.length>=4)saved.shift();
    const color=colors.find(c=>!saved.some(x=>x.color===c));
    saved.push({key:current.key,vehicle:current.name,name:'Scenario '+(++serial),model:m,cost:current.fitted,color});renderSaved();draw(m);
  };
}
root.shopUpdateDyno=function(data){
  if(!$('dynoPanel'))return;
  if(!current||current.key!==data.key){['dynoBase','dynoGain','dynoRpm'].forEach(id=>$(id).value='');['dynoLow','dynoMid','dynoHigh','dynoLoss'].forEach(id=>$(id).value='0');$('dynoMode').value='planner';marker=0;}
  current=data;
  ['dynoBase','dynoGain','dynoRpm','dynoLoss','dynoLow','dynoMid','dynoHigh'].forEach(id=>$(id).oninput=update);
  $('dynoMode').onchange=update;
  $('dynoUnit').onchange=e=>{unit=e.target.value;if(latest){inspect(marker);draw(latest);}};
  $('dynoRpmCursor').oninput=e=>{stopPull();inspect(Number(e.target.value));if(latest)draw(latest);};
  $('dynoCanvas').onpointermove=e=>{if(!latest||frame)return;const r=e.currentTarget.getBoundingClientRect(),l=r.width<340?37:48;inspect((e.clientX-r.left-l)/(r.width-l-12)*60);draw(latest);};
  $('dynoRun').onclick=runPull;$('dynoCsv').onclick=exportCsv;
  $('dynoClear').onclick=()=>{saved=[];serial=0;renderSaved();if(latest)draw(latest);};
  update();
};
if(root.ResizeObserver&&$('dynoCanvas'))new root.ResizeObserver(()=>{if(latest)draw(latest);}).observe($('dynoCanvas').parentElement);
})(typeof window==='undefined'?globalThis:window);
