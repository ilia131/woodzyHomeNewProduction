import { backendApi } from "../../../lib/backend-api";

export const dynamic = "force-dynamic";

const requestHeaders = ["accept", "content-type", "origin", "referer", "x-csrftoken"];
const storefrontCookies = new Set(["csrftoken", "khaneh_access", "khaneh_refresh", "khaneh_cart"]);

function failure(status: number) {
  return Response.json({ detail: "ارتباط با فروشگاه برقرار نشد." }, {
    status,
    headers: { "Cache-Control": "no-store" },
  });
}

async function forward(request: Request) {
  const incoming = new URL(request.url);
  const path = incoming.pathname.slice("/store-api/".length).replace(/\/+$/, "");
  if (!path || path.split("/").some(segment => {
    try {
      const decoded = decodeURIComponent(segment);
      return !decoded || decoded === "." || decoded === ".." || /[\\/%\x00-\x1f]/.test(decoded);
    } catch {
      return true;
    }
  })) return failure(404);
  const target = `${backendApi()}/${path}/${incoming.search}`;
  const headers = new Headers();
  if (process.env.PUBLIC_SITE_URL?.startsWith("https://")) {
    headers.set("X-Forwarded-Proto", "https");
  }
  for (const name of requestHeaders) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  const cookies = (request.headers.get("cookie") ?? "").split(";")
    .map(cookie => cookie.trim())
    .filter(cookie => storefrontCookies.has(cookie.split("=", 1)[0]));
  if (cookies.length) headers.set("cookie", cookies.join("; "));

  const deadline = AbortSignal.timeout(7000);
  try {
    const upstream = await fetch(target, {
      method: request.method,
      headers,
      body: request.method === "GET" ? undefined : await request.arrayBuffer(),
      redirect: "manual",
      cache: "no-store",
      signal: AbortSignal.any([request.signal, deadline]),
    });
    const contentType = upstream.headers.get("content-type");
    if (upstream.status >= 300 && upstream.status < 400) return failure(502);
    if (upstream.status !== 204 && !contentType?.startsWith("application/json")) {
      return failure(upstream.ok ? 502 : upstream.status);
    }
    const responseHeaders = new Headers({ "Cache-Control": "no-store" });
    if (contentType) responseHeaders.set("Content-Type", contentType);
    for (const cookie of upstream.headers.getSetCookie()) {
      if (storefrontCookies.has(cookie.split("=", 1)[0])) responseHeaders.append("Set-Cookie", cookie);
    }
    return new Response(upstream.body, { status: upstream.status, headers: responseHeaders });
  } catch {
    return failure(deadline.aborted ? 504 : 502);
  }
}

export { forward as GET, forward as POST, forward as PUT, forward as PATCH, forward as DELETE };
