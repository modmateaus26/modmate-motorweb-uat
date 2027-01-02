/* Local-only DOM/event regression tests. No external network requests are possible. */
const fs=require('node:fs'), path=require('node:path'), vm=require('node:vm'), assert=require('node:assert/strict'), {execFileSync}=require('node:child_process'), {webcrypto}=require('node:crypto');
const root=path.resolve(__dirname,'../frontend');
const F=JSON.parse(execFileSync('python3',[path.join(__dirname,'business_portal_fixtures.py')],{encoding:'utf8',maxBuffer:2_000_000}));
const site=fs.readFileSync(path.join(root,'site-v2.js'),'utf8');
const fakeRef='STB-'+'A'.repeat(24), jsonResponse=(body,ok=true)=>({ok,json:async()=>body});
let count=0;
function test(name,fn){return Promise.resolve().then(fn).then(()=>{count++;console.log('PASS '+name);});}
function mock(page,{width=390,url='https://qa.invalid/'+page+'.html',endpoint='',handler,workshops}={}){
  const f=F[page], mail=[], network=[], nodes={}, hooks=[], listeners={};
  let document;
  class Element {
    constructor(id='',data={}){this.id=id;this.value=data.value||'';this.textContent=data.text||'';this.attrs={...data.attrs};this.events={};this.style={};this.children=[];this.dataset={};this.hidden=false;this.disabled='disabled' in (data.attrs||{});this.checked='checked' in (data.attrs||{});this.classes=new Set((this.attrs.class||'').split(/\s+/));this.classList={add:(...c)=>c.forEach(x=>this.classes.add(x)),remove:(...c)=>c.forEach(x=>this.classes.delete(x)),toggle:(x,b)=>{if(b===undefined)b=!this.classes.has(x);b?this.classes.add(x):this.classes.delete(x);return b},contains:x=>this.classes.has(x)}}
    getAttribute(k){return this.attrs[k]??null} setAttribute(k,v){this.attrs[k]=v} removeAttribute(k){delete this.attrs[k]}
    addEventListener(k,fn){(this.events[k]??=[]).push(fn)}
    async fire(k,e={}){for(const fn of this.events[k]??[])await fn({preventDefault(){},target:this,...e});if(this['on'+k])await this['on'+k]({preventDefault(){},target:this,...e})}
    focus(){document.activeElement=this} scrollIntoView(){}
    contains(e){return e===this||this.children.includes(e)} getClientRects(){return []}
    appendChild(e){this.children.push(e);return e} remove(){} replaceChildren(){this.children=[]}
    querySelectorAll(s){if(s==='a')return this.children;if(s==='input, select, textarea')return [];return []}
    querySelector(s){if(s==='a')return this.children[0];if(!this.subnodes)this.subnodes={};return this.subnodes[s]??=new Element()}
    click(){if(this.href?.startsWith('mailto:'))mail.push(this.href);return this.fire('click')}
    reportValidity(){return this.valid!==false}
    reset(){this.resetCalled=true;for(const n of Object.values(nodes))n.value=''}
  }
  for(const [id,data] of Object.entries(f.ids))nodes[id]=new Element(id,data);
  const nav=nodes['site-nav'];if(nav)nav.children=f.nav.map(({href,text})=>new Element('',{text,attrs:{href}}));
  const buttons=f.plans.map(x=>{const n=new Element('',{text:x.text});n.dataset.plan=x.plan;return n});
  for(let i=0;i<f.hooks;i++)hooks.push(new Element());
  document={getElementById:id=>nodes[id]||null,querySelector:()=>null,querySelectorAll:s=>s==='.choose-plan'?buttons:s==='[data-report-hook]'?hooks:[],body:new Element('body',{attrs:{class:f.bodyClass}}),head:new Element('head'),documentElement:new Element('html'),createElement:()=>new Element(),readyState:'complete',addEventListener:(k,fn)=>(listeners['doc:'+k]??=[]).push(fn)};
  let current=new URL(url);
  const loc={get href(){return current.href},get origin(){return current.origin},get pathname(){return current.pathname},get search(){return current.search},get hash(){return current.hash},set hash(x){current.hash=x},replace:x=>{current=new URL(x,current)},assign:x=>{current=new URL(x,current)}};
  const store=new Map(), storage={setItem:(k,v)=>store.set(k,v),getItem:k=>store.get(k)||null,removeItem:k=>store.delete(k)};
  const ctx={console,URL,URLSearchParams,document,location:loc,history:{replaceState:(_,__,x)=>loc.replace(x),scrollRestoration:'auto'},crypto:webcrypto,AbortSignal,matchMedia:expr=>({matches:width<=Number(expr.match(/(\d+)px/)[1]),addEventListener:(k,fn)=>(listeners['mq:'+k]??=[]).push(fn)}),addEventListener:(k,fn)=>(listeners[k]??=[]).push(fn),setTimeout:()=>0,clearTimeout(){},requestAnimationFrame:fn=>fn(),sessionStorage:storage,localStorage:storage,STB_BUSINESS_INTAKE_ENDPOINT:endpoint,
    fetch:async(u,opts)=>{network.push({u,opts});if(u==='workshops.json')return jsonResponse({status:'live',workshops:workshops||JSON.parse(fs.readFileSync(path.join(root,'workshops.json'),'utf8')).workshops});if(handler)return handler(u,opts);throw new Error('Unexpected network request');}};
  ctx.window=ctx;vm.createContext(ctx);
  return {ctx,nodes,nav,buttons,hooks,mail,network,loc,document,run:x=>vm.runInContext(x,ctx),async fire(k,e={}){for(const fn of listeners[k]??[])await fn({preventDefault(){},...e})}};
}
function fillWorkshop(m,plan='featured_founding'){
  const values={listingBusiness:'QA Workshop',listingContact:'QA',listingEmail:'qa@example.invalid',listingPhone:'0400000000',listingLocation:'Sunshine 3020',listingWebsite:'https://example.invalid',listingSpecialty:'Dyno tuning',listingDetails:'QA only',listingPlan:plan};
  for(const [k,v] of Object.entries(values))m.nodes[k].value=v;m.nodes.listingConfirm.checked=true;
}
function fillContact(m){
  m.nodes.contactName.value='QA Supplier';m.nodes.contactEmail.value='qa@example.invalid';m.nodes.contactMessage.value='QA catalogue enquiry';m.nodes.contactType.value='supplier';
}
(async()=>{
  await test('four real plan options and plan actions',async()=>{
    const m=mock('business');m.run(site);assert.deepEqual(F.business.planoptions,['','basic','featured_founding','featured','premium']);assert.equal(m.buttons.length,4);
    for(const btn of m.buttons){await btn.fire('click');assert.equal(m.nodes.listingPlan.value,btn.dataset.plan);assert.equal(m.document.activeElement.id,'listingBusiness')}
  });
  await test('unconfigured workshop submit disabled and manual email retained',async()=>{
    const m=mock('business');m.run(site);fillWorkshop(m);assert.equal(m.nodes.applicationSubmit.disabled,true);await m.nodes.workshopApplication.fire('submit');assert.equal(m.mail.length,0);assert.equal(m.network.length,0);
    await m.nodes.applicationEmail.fire('click');assert.equal(m.mail.length,1);assert.match(decodeURIComponent(m.mail[0]),/A\$49\/month/);assert.match(m.nodes.applicationStatus.textContent,/Nothing has been sent/);assert.equal(m.nodes.listingBusiness.value,'QA Workshop');
  });
  await test('supplier and advertising contact entry with type preselection',async()=>{
    for(const type of ['supplier','advertising','catalogue']){
      const m=mock('contact',{url:'https://qa.invalid/contact.html?type='+type+'#contact'});m.run(site);assert.equal(m.nodes.contactType.value,type);assert.ok(m.nodes.contactTypeHint.textContent.length>0);
    }
    const html=fs.readFileSync(path.join(root,'business.html'),'utf8');assert.match(html,/contact\.html\?type=supplier#contact/);assert.match(html,/contact\.html\?type=advertising#contact/);
  });
  await test('contact email fallback retains all original fields',async()=>{
    const m=mock('contact');m.run(site);fillContact(m);await m.nodes.contactEmailDraft.fire('click');assert.equal(m.network.length,0);assert.match(decodeURIComponent(m.mail[0]),/Parts supplier partnership/);assert.equal(m.nodes.contactMessage.value,'QA catalogue enquiry');
  });
  await test('workshop server receipt, actual plan ID, no automatic email',async()=>{
    const m=mock('business',{endpoint:'/api/business-enquiries',handler:()=>jsonResponse({accepted:true,reference:fakeRef})});m.run(site);fillWorkshop(m);
    await m.nodes.workshopApplication.fire('submit');const body=JSON.parse(m.network[0].opts.body);assert.equal(body.plan,'featured_founding');assert.equal(body.confirmation,true);assert.ok(body.request_id);assert.equal(m.mail.length,0);assert.equal(m.nodes.workshopApplication.resetCalled,true);assert.ok(m.nodes.applicationStatus.textContent.includes(fakeRef));
  });
  await test('failed or malformed success preserves user data and reuses id',async()=>{
    let attempt=0;const m=mock('contact',{endpoint:'/api/business-enquiries',handler:()=>++attempt===1?jsonResponse({accepted:true,reference:'invalid'}):jsonResponse({accepted:true,reference:fakeRef})});
    m.run(site);fillContact(m);await m.nodes.contactForm.fire('submit');assert.match(m.nodes.contactStatus.textContent,/retained/);assert.equal(m.nodes.contactMessage.value,'QA catalogue enquiry');assert.equal(m.nodes.contactSubmit.disabled,false);await m.nodes.contactForm.fire('submit');
    const [one,two]=m.network.map(r=>JSON.parse(r.opts.body));assert.equal(one.request_id,two.request_id);assert.equal(two.enquiry_type,'supplier');assert.equal(m.nodes.contactForm.resetCalled,true);
  });
  await test('duplicate clicks suppressed while request is in flight',async()=>{
    let resolve;const m=mock('contact',{endpoint:'/api/business-enquiries',handler:()=>new Promise(r=>resolve=r)});m.run(site);fillContact(m);const first=m.nodes.contactForm.fire('submit');assert.equal(m.nodes.contactSubmit.disabled,true);await m.nodes.contactForm.fire('submit');assert.equal(m.network.length,1);resolve(jsonResponse({accepted:true,reference:fakeRef}));await first;assert.equal(m.nodes.contactSubmit.disabled,false);
  });
  await test('no submission when required confirmation or honeypot fails',async()=>{
    const m=mock('business',{endpoint:'/api/business-enquiries'});m.run(site);fillWorkshop(m);m.nodes.listingConfirm.checked=false;await m.nodes.workshopApplication.fire('submit');assert.equal(m.network.length,0);m.nodes.listingConfirm.checked=true;m.nodes.listingHoneypot.value='spam';await m.nodes.workshopApplication.fire('submit');assert.equal(m.network.length,0);
  });
  await test('direct legacy redirects preserve query and restored anchor',async()=>{
    for(const page of ['index','workshops']){
      const m=mock(page,{url:'https://qa.invalid/'+page+'.html?utm_source=qa&session_id=secret-qa#list-workshop'});for(const code of F[page].inline)m.run(code);assert.equal(m.loc.href,'https://qa.invalid/business.html?utm_source=qa#list-workshop');
    }
    const n=mock('workshops');for(const code of F.workshops.inline)n.run(code);n.run(site);n.loc.hash='list-workshop';await n.fire('hashchange');assert.match(n.loc.href,/\/business.html#list-workshop$/);
    const b=mock('business',{url:'https://qa.invalid/business.html?utm_source=qa#list-workshop'});for(const code of F.business.inline)b.run(code);b.run(site);assert.equal(b.loc.href,'https://qa.invalid/business.html?utm_source=qa#list-workshop');
  });
  await test('each retrieved public page has one portal navigation link',async()=>{
    for(const [page,f] of Object.entries(F)){assert.equal(f.nav.filter(a=>new URL(a.href,'https://qa.invalid/'+page+'.html').pathname==='/business.html').length,1,page)}
  });
  await test('mobile event logic across command and article breakpoints',async()=>{
    for(const page of ['business','guides/audi-s3-8v']){
      for(const width of [320,390,768,850,851,1024,1180,1280,1360,1361,1440]){
        const m=mock(page,{width});m.run(site);const t=m.nodes.menuToggle,open=width<=(page==='business'?1360:1024);
        await t.fire('click');assert.equal(t.getAttribute('aria-expanded'),String(open));if(!open)continue;
        assert.equal(m.document.activeElement,m.nav.children[0]);await m.fire('doc:keydown',{key:'Escape'});assert.equal(t.getAttribute('aria-expanded'),'false');assert.equal(m.document.activeElement,t);
      }
    }
  });
  await test('real directory data and suburb filtering',async()=>{
    const m=mock('workshops');m.run(site);await new Promise(setImmediate);assert.equal(m.nodes.directoryResults.children.length,1);assert.equal(m.nodes.directoryResults.children[0].querySelector('h3').textContent,'999Brakes');m.nodes.directorySuburb.value='Lid NSW 214';await m.nodes.directorySuburb.fire('input');assert.equal(m.nodes.directoryResults.children.length,1);m.nodes.directorySuburb.value='No match';await m.nodes.directorySuburb.fire('input');assert.equal(m.nodes.directoryEmpty.hidden,false);
  });
  await test('paid ranking, disclosures, and safe approved-only media/actions',async()=>{
    const rows=[{name:'Basic',suburb:'Sunshine',specialty:'Dyno tuning',tier:'premium'},{name:'Featured',approved:true,tier:'featured',suburb:'Sunshine',specialty:'Dyno tuning',website:'javascript:alert(1)',phone:'0400000000'},{name:'Premium',approved:true,tier:'premium',suburb:'Sunshine',specialty:'Dyno tuning',booking:'https://example.invalid/book',photos:['/photos/approved.jpg','https://other.invalid/tracking.jpg']},{name:'Pending',approved:false,tier:'premium',suburb:'Sunshine'}];
    const m=mock('workshops',{workshops:rows});m.run(site);await new Promise(setImmediate);const items=m.nodes.directoryResults.children;assert.deepEqual(items.map(x=>x.querySelector('h3').textContent),['Premium','Featured','Basic']);
    assert.ok(items[0].children.some(x=>x.textContent.includes('Paid placement')));assert.ok(items[1].children.some(x=>x.textContent.includes('Paid placement')));assert.deepEqual(items[2].children.map(x=>x.textContent),['Find on Google Maps']);
    assert.equal(items[0].children.find(x=>x.className==='directory-photos').children.length,1);
    assert.equal(items[1].children.find(x=>x.className==='directory-actions').children.length,1);
  });
  await test('existing checkout destination and price labels unchanged',async()=>{
    const home=fs.readFileSync(path.join(root,'index.html'),'utf8');
    for(const id of ['reportExplainer','paywallStatus','visualGarage','dynoPanel']){
      assert.equal(home.split('id="'+id+'"').length-1,1,id);
    }
    assert.deepEqual(F.index.report_ctas,[['https://api.shopthebuild.com.au/builds','Unlock build report'],['https://api.shopthebuild.com.au/builds','A$1.10 for one report'],['https://api.shopthebuild.com.au/builds','A$5 once for unlimited builds']]);
    const m=mock('index',{handler:()=>jsonResponse({unlocked:true,sessionId:'cs_test_mock',proof:'a'.repeat(64)})});m.ctx.PAYWALL_ENABLED=true;m.ctx.PAYWALL_API_BASE='https://api.shopthebuild.com.au';m.run(fs.readFileSync(path.join(root,'paywall.js'),'utf8'));m.ctx.shopRememberReport('QA_ONLY');await m.hooks[0].fire('click');await new Promise(setImmediate);assert.match(m.nodes.paywallStatus.textContent,/Report unlocked/);
    const merch=fs.readFileSync(path.join(root,'merch.js'),'utf8'),fn=merch.slice(merch.indexOf('  async function buy()'),merch.indexOf('  if (cartButton) cartButton.addEventListener'));
    const c=mock('merch',{handler:()=>jsonResponse({},false)});Object.assign(c.ctx,{enabled:true,checkoutPending:false,renderCart(){},cart:[{sku:'stb-tee',colour:'black',size:'M',option:'',quantity:1}],cartButton:{disabled:false},cartStatus:{textContent:''},api:'https://api.shopthebuild.com.au'});await c.run(fn+'\nbuy()');assert.match(c.network[0].u,/create-merch-checkout-session$/);assert.match(c.ctx.cartStatus.textContent,/Nothing has been charged/);
  });
  console.log(count+' portal regression groups passed');
})().catch(e=>{console.error(e);process.exit(1)});
