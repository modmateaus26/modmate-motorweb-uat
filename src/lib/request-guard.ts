import { NextRequest } from "next/server";

/** Block cross-site state-changing requests when Sec-Fetch-Site is present. */
export function assertSameOriginMutation(request: NextRequest): Response | null {
  const site = request.headers.get("sec-fetch-site");
  if (site && site !== "same-origin" && site !== "none") {
    return Response.json({ error: "Forbidden" }, { status: 403 });
  }
  return null;
}
