/* Development-only client for the future authenticated build API.
 * Same-origin requests keep session cookies out of JavaScript.
 */
export async function buildApi(path, body) {
  const allowed = new Set(["session","checkout","garage","report"]);
  if (!allowed.has(path)) throw new Error("Unknown build endpoint");
  const response = await fetch("/api/build/" + path, {
    method: body === undefined ? "GET" : "POST",
    credentials: "same-origin",
    cache: "no-store",
    headers: body === undefined ? {} : {"Content-Type":"application/json"},
    ...(body === undefined ? {} : {body:JSON.stringify(body)})
  });
  if (!response.ok) throw new Error(response.status === 401 ? "Please sign in first." : "Build service unavailable. Please try again.");
  return response.json();
}
export const getGarage = () => buildApi("garage");
export const getSession = () => buildApi("session");
export const startBuildCheckout = (vehicle, offer, mode, budget_cents) => {
  if (!["single","unlimited"].includes(offer)) throw new Error("Invalid offer");
  return buildApi("checkout",{vehicle,offer,mode,budget_cents});
};
export const requestBuild = (vehicle, mode, budget_cents, order_id) => {
  if (!["safe_power","maximum_power","best_value"].includes(mode)) throw new Error("Invalid build mode");
  return buildApi("report",{vehicle,mode,budget_cents,order_id});
};
