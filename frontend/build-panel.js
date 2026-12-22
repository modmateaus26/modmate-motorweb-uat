import {getGarage,getSession,startBuildCheckout,requestBuild} from "./build-api.js";

// Mount only on an explicitly enabled development page.
export function mountBuildPanel(root, getVehicle) {
  root.innerHTML = '<h2>AI Build Advisor</h2><p>Choose a build goal and budget.</p><label>Build goal <select data-mode><option value="safe_power">Safe Power</option><option value="maximum_power">Maximum Power</option><option value="best_value">Best Value</option></select></label><label>Budget (AUD) <input data-budget type="number" min="1" step="1" value="2000"></label><button data-single>Single report — A$1.10 once</button><button data-unlimited>Unlimited builds for one vehicle — A$5.00 once · no expiry</button><button data-report>Generate report</button><button data-garage>My Garage</button><p role="status" data-status></p><pre data-result></pre>';
  const q = s => root.querySelector(s);
  let busy=false;
  async function run(fn) {
    if(busy) return;
    busy=true;
    q("[data-status]").textContent="Working…";
    try { await fn(); q("[data-status]").textContent=""; }
    catch(e) { q("[data-status]").textContent=e.message; }
    finally {busy=false;}
  }
  function vehicle() {
    const v=getVehicle();
    if(!v || !v.plate || !v.state) throw new Error("Select a registered vehicle first.");
    return v;
  }
  async function checkout(offer) {
    const s=await getSession();
    if(!s.account) throw new Error("Please sign in first.");
    const result=await startBuildCheckout(vehicle(),offer,q("[data-mode]").value,Math.round(Number(q("[data-budget]").value)*100));
    const url=new URL(result.checkout_url);
    if(url.protocol!=="https:" || url.hostname!=="checkout.stripe.com") throw new Error("Invalid checkout destination.");
    if(offer==="single") sessionStorage.setItem("stb_build_order",result.order_id);
    else sessionStorage.removeItem("stb_build_order");
    location.assign(url.href);
  }
  q("[data-single]").onclick=()=>run(()=>checkout("single"));
  q("[data-unlimited]").onclick=()=>run(()=>checkout("unlimited"));
  q("[data-report]").onclick=()=>run(async()=>{
    const cents=Math.round(Number(q("[data-budget]").value)*100);
    if(!Number.isSafeInteger(cents)||cents<=0) throw new Error("Enter a positive budget.");
    const result=await requestBuild(vehicle(),q("[data-mode]").value,cents,sessionStorage.getItem("stb_build_order"));
    sessionStorage.removeItem("stb_build_order");
    q("[data-result]").textContent=JSON.stringify(result,null,2);
  });
  q("[data-garage]").onclick=()=>run(async()=>{
    q("[data-result]").textContent=JSON.stringify(await getGarage(),null,2);
  });
}
