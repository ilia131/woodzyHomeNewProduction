let csrfRequest: Promise<string> | undefined;
let refreshRequest: Promise<boolean> | undefined;

async function csrf() {
  csrfRequest ??= fetch("/api/v1/auth/csrf/", { cache: "no-store" })
    .then(async (response) => {
      if (!response.ok) throw new ApiError(response.status, "ارتباط با فروشگاه برقرار نشد.");
      const data = await response.json() as { token: string };
      return data.token;
    })
    .catch((error: unknown) => {
      csrfRequest = undefined;
      throw error;
    });
  return csrfRequest;
}

export class ApiError extends Error {
  constructor(public status: number, message: string) {
    super(message);
  }
}

function errorMessage(value: unknown): string | undefined {
  if (typeof value === "string") return /[\u0600-\u06ff]/.test(value) ? value : undefined;
  if (value && typeof value === "object") {
    return Object.values(value).map(errorMessage).find(Boolean);
  }
  return undefined;
}

function renew() {
  refreshRequest ??= csrf().then((token) => fetch("/api/v1/auth/refresh/", {
    method: "POST", headers: { "X-CSRFToken": token },
  })).then(async (response) => {
    if (response.status === 401 || response.status === 403) {
      await fetch("/api/v1/auth/logout/", { method: "POST", headers: { "X-CSRFToken": await csrf() } });
    }
    return response.ok;
  }).finally(() => { refreshRequest = undefined; });
  return refreshRequest;
}

export async function api<T>(path: string, method = "GET", payload?: unknown): Promise<T> {
  try {
    const headers: Record<string, string> = {};
    if (method !== "GET") headers["X-CSRFToken"] = await csrf();
    if (payload !== undefined) headers["Content-Type"] = "application/json";
    const options = { method, headers, body: payload === undefined ? undefined : JSON.stringify(payload) };
    let response = await fetch(`/api/v1/${path}`, options);
    if (response.status === 401 && !/^auth\/(login|register|password\/reset|password\/confirm)\//.test(path)) {
      if (await renew() || path.startsWith("cart/")) response = await fetch(`/api/v1/${path}`, options);
    }
    if (!response.ok) {
      const fallback = response.status === 401 ? "برای ادامه وارد حساب شوید." : "انجام درخواست ممکن نبود.";
      throw new ApiError(response.status, errorMessage(await response.json().catch(() => null)) ?? fallback);
    }
    return response.status === 204 ? undefined as T : await response.json() as T;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError(0, "ارتباط با فروشگاه برقرار نشد. دوباره تلاش کنید.");
  }
}
