import {mountGoogleLogin} from "./google-signin.js";
const el = id => document.getElementById(id);
const query = new URLSearchParams(location.search);
const request = () => ({
  vehicle: {state:"VIC", plate:el("plate").value},
  mode:el("goal").value, budget_cents:Math.round(Number(el("budget").value)*100)
});
async function api(path, body) {
  const response = await fetch("/api/build/"+path, body ? {
    method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(body)
  } : {});
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Please try again.");
  return data;
}
async function run(action) {
  const buttons = document.querySelectorAll("main button");
  buttons.forEach(b => b.disabled=true);
  el("status").textContent="Checking your garage…";
  try {
    el("status").textContent=await action();
  } catch(error) {
    el("status").textContent=error.message+" Refresh to retry or check My Garage before paying again.";
  } finally {
    buttons.forEach(b => b.disabled=false);
  }
}
async function refresh() {
  const {builds}=await api("garage");
  el("garage").textContent=builds.length ? "" : "Your saved reports will appear here.";
  for (const {plate,report,created_at} of builds) {
    const item=document.createElement("details");
    const title=document.createElement("summary");
    title.textContent=plate+" · "+new Date(created_at*1000).toLocaleString()+" · A$"+(report.parts_total_cents/100).toFixed(2);
    item.append(title);
    for (const part of report.parts) {
      const line=document.createElement("p");
      line.textContent=part.name+" · A$"+(part.price_cents/100).toFixed(2);
      item.append(line);
    }
    item.append(report.notice);
    el("garage").append(item);
  }
  const orders=await api("access");
  el("access").replaceChildren();
  for (const order of orders) {
    const button=document.createElement("button");
    button.textContent=order.offer==="monthly" ? "Check subscription and build" : "Generate paid report · A$"+order.budget_cents/100+" budget";
    button.onclick=()=>run(()=>generate(order));
    el("access").append(button);
  }
  return orders;
}
async function generate(order) {
  const body=order.offer==="monthly" ? request() : {...order,vehicle:{state:"VIC",plate:"STBTEST"}};
  await api("report",{...body,order_id:order.order_id});
  await refresh();
  el("garage").firstElementChild.open=true;
  return "Report saved to My Garage.";
}
async function signedIn() {
  el("login").replaceChildren();
  document.querySelector("main").hidden=false;
  await refresh();
  if(query.get("checkout")==="cancelled") return "Checkout cancelled.";
  if(query.get("checkout")!=="success") return "";
  const order_id=query.get("order_id");
  const result=await api("checkout/verify",{order_id,session_id:query.get("session_id")});
  history.replaceState(null,"","/");
  el("goal").value=result.mode;
  el("budget").value=result.budget_cents/100;
  const order=(await refresh()).find(o=>o.order_id===order_id);
  return order ? generate(order) : "Already saved to My Garage.";
}
for(const button of document.querySelectorAll("[data-offer]")) {
  button.onclick=()=>run(async()=>{
    const {checkout_url}=await api("checkout",{...request(),offer:button.dataset.offer});
    location.assign(checkout_url);
    return "Opening Stripe test checkout…";
  });
}
el("logout").onclick=()=>run(async()=>{await api("logout",{});location.replace("/");return "";});
run(async()=>{
  if((await api("session")).account) return signedIn();
  await mountGoogleLogin(el("login"),()=>run(signedIn));
  return "Sign in to start or reopen a build.";
});
