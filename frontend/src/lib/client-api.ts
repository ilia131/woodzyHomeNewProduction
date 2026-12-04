const REQUEST_TIMEOUT_MS = 8000;
const TIMEOUT_MESSAGE = "پاسخ فروشگاه به‌موقع نرسید. دوباره تلاش کنید.";

let csrfRequest: Promise<string> | undefined;
let refreshRequest: Promise<boolean> | undefined;

async function csrf() {
  csrfRequest ??= fetch("/store-api/auth/csrf/", { cache: "no-store", signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS) })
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

function withinDeadline<T>(pending: Promise<T>, signal: AbortSignal): Promise<T> {
  return new Promise((resolve, reject) => {
    const abort = () => reject(signal.reason);
    pending.then(resolve, reject).finally(() => signal.removeEventListener("abort", abort));
    if (signal.aborted) abort();
    else signal.addEventListener("abort", abort, { once: true });
  });
}

function renew() {
  if (refreshRequest) return refreshRequest;
  const signal = AbortSignal.timeout(REQUEST_TIMEOUT_MS);
  refreshRequest = withinDeadline(csrf(), signal).then((token) => fetch("/store-api/auth/refresh/", {
    signal,
    method: "POST", headers: { "X-CSRFToken": token },
  })).then(async (response) => {
    if (response.status === 401 || response.status === 403) {
      await fetch("/store-api/auth/logout/", { method: "POST", signal, headers: { "X-CSRFToken": await withinDeadline(csrf(), signal) } });
    }
    return response.ok;
  }).finally(() => { refreshRequest = undefined; });
  return refreshRequest;
}

export async function api<T>(path: string, method = "GET", payload?: unknown): Promise<T> {
  const signal = AbortSignal.timeout(REQUEST_TIMEOUT_MS);
  try {
    const headers: Record<string, string> = {};
    if (method !== "GET") headers["X-CSRFToken"] = await withinDeadline(csrf(), signal);
    if (payload !== undefined) headers["Content-Type"] = "application/json";
    const options = { method, headers, signal, body: payload === undefined ? undefined : JSON.stringify(payload) };
    let response = await fetch(`/store-api/${path}`, options);
    if (response.status === 401 && !/^auth\/(login|register|password\/reset|password\/confirm)\//.test(path)) {
      if (await withinDeadline(renew(), signal) || path.startsWith("cart/")) response = await fetch(`/store-api/${path}`, options);
    }
    if (!response.ok) {
      if (response.status === 504) throw new ApiError(504, TIMEOUT_MESSAGE);
      const fallback = response.status === 401 ? "برای ادامه وارد حساب شوید." : "انجام درخواست ممکن نبود.";
      const message = errorMessage(await response.json().catch(() => null));
      signal.throwIfAborted();
      throw new ApiError(response.status, message ?? fallback);
    }
    return response.status === 204 ? undefined as T : await response.json() as T;
  } catch (error) {
    if (signal.aborted || (error instanceof DOMException && error.name === "TimeoutError")
        || (error instanceof ApiError && error.status === 504)) {
      throw new ApiError(504, path === "auth/register/"
        ? "پاسخ ثبت‌نام به‌موقع نرسید. اگر حسابتان ساخته شده، از صفحهٔ ورود وارد شوید. در غیر این صورت دوباره تلاش کنید."
        : TIMEOUT_MESSAGE);
    }
    if (error instanceof ApiError) throw error;
    throw new ApiError(0, "ارتباط با فروشگاه برقرار نشد. دوباره تلاش کنید.");
  }
}
