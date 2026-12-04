(() => {
  'use strict';
  const reserved=new Set(['__proto__','prototype','constructor']);
  const textOK=s=>s.length>0 && /^[\p{L}\p{N} .,'’()\/+_–-]+$/u.test(s) && !reserved.has(s.toLowerCase());
  document.querySelectorAll('.vehicle-entry').forEach(panel=>{
    panel.querySelector('.use-vehicle').addEventListener('click',()=>{
      const read=name=>panel.querySelector(`[data-entry="${name}"]`).value.trim();
      let mk=read('make'),mo=read('model'); const yr=read('year'),body=read('body'),status=panel.querySelector('.entry-status');
      if(!textOK(mk)||!textOK(mo)){status.textContent='Enter a make and model using letters, numbers and normal punctuation.';return;}
      if(!/^\d{4}$/.test(yr)||+yr<1886||+yr>new Date().getFullYear()+1){status.textContent='Enter a valid four-digit build year.';return;}
      mk=Object.keys(vehicles).find(k=>k.toLowerCase()===mk.toLowerCase())||mk;
      if(!Object.hasOwn(vehicles,mk))vehicles[mk]=Object.create(null);
      mo=Object.keys(vehicles[mk]).find(k=>k.toLowerCase()===mo.toLowerCase())||mo;
      if(!Object.hasOwn(vehicles[mk],mo))vehicles[mk][mo]=Object.create(null);
      if(!Object.hasOwn(vehicles[mk][mo],yr))vehicles[mk][mo][yr]=['User-entered vehicle — engine and application not checked',null,{bodyStyles:[body],identityOnly:true,manual:true}];
      const addOption=(el,value)=>{if(!Array.from(el.options).some(o=>o.value===value))el.add(new Option(value,value));};
      addOption(make,mk);make.value=mk;make.onchange();model.value=mo;model.onchange();year.value=yr;year.onchange();engine.value=vehicles[mk][mo][yr][0];
      selectedMods.clear();
      window.dispatchEvent(new CustomEvent('modmate:vehicle-added',{detail:{make:mk,model:mo,year:yr,body}}));
      status.textContent=`${yr} ${mk} ${mo} selected. Product fitment is not yet checked.`;
      if(panel.closest('#finder'))runVehicle();
      panel.open=false;
    });
  });
})();
