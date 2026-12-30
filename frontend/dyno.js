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
function model({kw,profile='na',mods=[],manual=null,loss=0,maxRpm}){
  if(!Number.isFinite(kw)||kw<=0||kw>2000)return null;
  const p=profiles[profile]||profiles.na, end=maxRpm===undefined?p.rpm:maxRpm;
  if(!Number.isFinite(end)||end<2500||end>12000||!Number.isFinite(loss)||loss<0||loss>50) return null;
  if(manual!==null&&(!Number.isFinite(manual)||manual< -50||manual>100))return null;
  const [low,high]=manual===null?gainRange(mods):[manual,manual];
  const middle=(low+high)/2, start=1000, step=(end-start)/(p.shape.length-1), torque=p.shape;
  // Normalize power so the highest sampled engine power equals the supplied peak.
  const points=Array.from({length:61},(_,i)=>{
    const rpm=start+(end-start)*i/60, pos=(rpm-start)/step, a=Math.min(5,Math.floor(pos)), mix=pos-a;
    return {rpm,shape:torque[a]+(torque[a+1]-torque[a])*mix};
  });
  const scale=kw/Math.max(...points.map(x=>x.rpm*x.shape/RAD)), factor=1-loss/100;
  const rows=points.map(({rpm,shape})=>{
    const nm=shape*scale*factor, base=nm*rpm/RAD;
    return {rpm,base,modified:base*(1+middle/100),low:base*(1+low/100),high:base*(1+high/100),nm,modifiedNm:nm*(1+middle/100),lowNm:nm*(1+low/100),highNm:nm*(1+high/100)};
  });
  const peak=key=>Math.max(...rows.map(x=>x[key]));
  return {rows,low,high,middle,stock:peak('base'),modified:peak('modified'),lowPeak:peak('low'),highPeak:peak('high'),stockNm:peak('nm'),modifiedNm:peak('modifiedNm'),end,loss};
}
const api={model,gainRange,HP,RAD};
if(typeof module==='object'&&module.exports)module.exports=api;
if(!root.document)return;
let current=null, unit='kw', saved=[], serial=0;
const $=id=>root.document.getElementById(id);
const fmt=(x,d=0)=>Number(x).toLocaleString('en-AU',{maximumFractionDigits:d,minimumFractionDigits:d});
const signed=x=>(x>0?'+':'')+fmt(x,1);
function readNumber(id){const el=$(id);return el.value.trim()===''?null:Number(el.value);}
function draw(m){
  const c=$('dynoCanvas'), rect=c.getBoundingClientRect();if(!rect.width)return;
  const w=Math.max(280,rect.width),h=300,dpr=Math.max(1,root.devicePixelRatio||1);
  c.width=w*dpr;c.height=h*dpr;const g=c.getContext('2d');g.scale(dpr,dpr);
  const pad={l:46,r:18,t:18,b:42}, W=w-pad.l-pad.r,H=h-pad.t-pad.b;
  const isTorque=unit==='nm', factor=unit==='hp'?HP:1;
  const stock=isTorque?'nm':'base',mod=isTorque?'modifiedNm':'modified',low=isTorque?'lowNm':'low',high=isTorque?'highNm':'high';
  const max=Math.max(...m.rows.flatMap(r=>[r[stock],r[high],r[mod]]))*factor;
  const tick=Math.max(1,Math.ceil(max/5/10)*10),top=tick*5;
  const x=r=>pad.l+(r-1000)/(m.end-1000)*W,y=v=>pad.t+H-v*factor/top*H;
  g.font='12px system-ui';g.fillStyle='#d9dce0';g.strokeStyle='#41464d';g.lineWidth=1;
  for(let i=0;i<=5;i++){const yy=pad.t+H-i*H/5;g.beginPath();g.moveTo(pad.l,yy);g.lineTo(w-pad.r,yy);g.stroke();g.textAlign='right';g.fillText(fmt(i*tick),pad.l-6,yy+4);}
  for(let i=0;i<=4;i++){const rpm=1000+(m.end-1000)*i/4;g.textAlign='center';g.fillText(fmt(rpm),x(rpm),h-19);}
  function line(key,color,dash=[]){g.beginPath();g.setLineDash(dash);g.strokeStyle=color;g.lineWidth=2.5;m.rows.forEach((r,i)=>i?g.lineTo(x(r.rpm),y(r[key])):g.moveTo(x(r.rpm),y(r[key])));g.stroke();g.setLineDash([]);}
  g.beginPath();m.rows.forEach((r,i)=>i?g.lineTo(x(r.rpm),y(r[high])):g.moveTo(x(r.rpm),y(r[high])));[...m.rows].reverse().forEach(r=>g.lineTo(x(r.rpm),y(r[low])));g.closePath();g.fillStyle='#c6ff0028';g.fill();
  line(stock,'#b8bec7',[6,5]);line(mod,'#c6ff00');
  g.fillStyle='#d9dce0';g.textAlign='left';g.fillText(isTorque?'Nm':unit==='hp'?'hp':'kW',4,12);g.textAlign='center';g.fillText('Engine RPM',pad.l+W/2,h-3);
}
function update(){
  if(!current||!$('dynoPanel'))return;
  const manualPower=readNumber('dynoBase'),manualGain=readNumber('dynoGain'),rpm=readNumber('dynoRpm'),loss=readNumber('dynoLoss');
  const kw=manualPower===null?current.kw:manualPower;
  const m=model({kw,profile:current.profile,mods:current.mods,manual:manualGain,loss:loss===null?NaN:loss,maxRpm:rpm===null?undefined:rpm});
  $('dynoVehicle').textContent=current.name;
  $('dynoBaseline').textContent=manualPower!==null?'User-entered engine peak (not verified).':current.kw?'Indicative catalogue engine peak: '+fmt(current.kw)+' kW. Confirm exact engine / trim.':'No exact factory peak available. Enter a confirmed engine peak to model a scenario.';
  $('dynoOutput').hidden=!m;$('dynoEmpty').hidden=!!m;
  if(!m){$('dynoEmpty').textContent='Enter valid peak power (1–2000 kW), optional RPM limit (2500–12000), net change (−50 to +100%) and drivetrain loss (0–50%).';return;}
  $('dynoStock').textContent=fmt(m.stock)+' kW · '+fmt(m.stock*HP)+' hp';
  $('dynoModified').textContent=fmt(m.modified)+' kW · '+fmt(m.modified*HP)+' hp';
  $('dynoDelta').textContent=signed(m.modified-m.stock)+' kW · '+signed((m.modified-m.stock)*HP)+' hp';
  $('dynoTorque').textContent=fmt(m.stockNm)+' → '+fmt(m.modifiedNm)+' Nm';
  $('dynoRange').textContent=manualGain===null?'Selected upgrade scenario: '+signed(m.low)+'% to '+signed(m.high)+'% (strongest listed range; not stacked).':'Your assumed net change: '+signed(m.middle)+'%.';
  $('dynoCost').textContent=current.fitted||'Quote required';
  const hp=(m.modified-m.stock)*HP;
  $('dynoValue').textContent=Number.isFinite(current.cost)&&current.cost>0&&hp>0?'A$'+fmt(current.cost/hp,2)+' / estimated hp gained':'Not available';
  $('dynoBasis').textContent=loss?'Illustrative wheel-equivalent power and torque at engine RPM, assuming '+loss+'% uniform loss. Not measured wheel torque.':'Illustrative engine output; no drivetrain loss applied.';
  $('dynoCanvas').setAttribute('aria-label','Illustrative '+(unit==='nm'?'torque':'power')+' curve; stock '+fmt(m.stock)+' kW, modified '+fmt(m.modified)+' kW; '+$('dynoRange').textContent);
  draw(m);
  $('dynoTable').replaceChildren(...m.rows.filter((_,i)=>i%10===0).map(r=>{const tr=root.document.createElement('tr');[fmt(r.rpm),fmt(r.base,1),fmt(r.modified,1),fmt(r.nm,1),fmt(r.modifiedNm,1)].forEach(v=>{const td=root.document.createElement('td');td.textContent=v;tr.append(td)});return tr;}));
  $('dynoSave').onclick=()=>{saved.push({vehicle:current.name,name:'Scenario '+(++serial),stock:m.stock,after:m.modified,delta:m.modified-m.stock,loss:m.loss,cost:current.fitted});if(saved.length>4)saved.shift();renderSaved();};
}
function renderSaved(){
  const table=$('dynoSaved');table.replaceChildren();
  saved.forEach((s,i)=>{const li=root.document.createElement('li');li.textContent=s.name+' · '+s.vehicle+' · '+fmt(s.stock)+' → '+fmt(s.after)+' kW ('+signed(s.delta)+' kW) · loss '+s.loss+'% · '+s.cost;table.append(li);});
  $('dynoClear').hidden=saved.length===0;
}
root.shopUpdateDyno=function(data){
  if(!$('dynoPanel'))return;
  if(!current||current.key!==data.key){['dynoBase','dynoGain','dynoRpm'].forEach(id=>$(id).value='');$('dynoLoss').value='0';}
  current=data;
  ['dynoBase','dynoGain','dynoRpm','dynoLoss'].forEach(id=>$(id).oninput=update);
  $('dynoUnit').onchange=e=>{unit=e.target.value;update();};
  $('dynoClear').onclick=()=>{saved=[];serial=0;renderSaved();};
  update();
};
if(root.ResizeObserver&&$('dynoCanvas'))new root.ResizeObserver(()=>{if(current)update();}).observe($('dynoCanvas').parentElement);
})(typeof window==='undefined'?globalThis:window);
