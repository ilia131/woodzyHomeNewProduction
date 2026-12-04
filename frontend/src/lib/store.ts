import { cache } from "react";

export const siteUrl = (process.env.PUBLIC_SITE_URL ?? "http://localhost:3000").replace(/\/$/, "");

export const readApi = cache(async <T,>(path: string): Promise<T | null> => {
  const api = process.env.INTERNAL_API_URL ?? "http://127.0.0.1:8000/api/v1";
  const response = await fetch(`${api.replace(/\/$/, "")}/${path}`, {
    cache: "no-store",
    headers: { "X-Forwarded-Proto": new URL(siteUrl).protocol.slice(0, -1) },
    signal: AbortSignal.timeout(8000),
  });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error("ارتباط با فروشگاه برقرار نشد.");
  return response.json() as Promise<T>;
});

export function mediaPath(value: string | null | undefined) {
  if (!value) return undefined;
  const url = new URL(value, siteUrl);
  return url.pathname.startsWith("/media/") ? url.pathname : undefined;
}

export function localPath(value: string | undefined) {
  return value?.startsWith("/") && !value.startsWith("//") && !/[\\\s]/.test(value) ? value : undefined;
}


export function routeSegment(value: string) {
  try {
    return decodeURIComponent(value);
  } catch {
    return value;
  }
}
