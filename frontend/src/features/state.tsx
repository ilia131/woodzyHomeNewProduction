"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { api, ApiError } from "../lib/client-api";

export function useRemote<T>(path: string) {
  const [data, setData] = useState<T>();
  const [failure, setFailure] = useState<ApiError>();
  const [pending, setPending] = useState(true);
  const reload = useCallback(async () => {
    setPending(true);
    setFailure(undefined);
    try { setData(await api<T>(path)); }
    catch (error) { setFailure(error as ApiError); }
    finally { setPending(false); }
  }, [path]);
  useEffect(() => {
    let active = true;
    api<T>(path).then((result) => {
      if (active) { setData(result); setFailure(undefined); setPending(false); }
    }, (error: ApiError) => {
      if (active) { setFailure(error); setPending(false); }
    });
    return () => { active = false; };
  }, [path]);
  return { data, setData, failure, pending, reload };
}

export function useAction() {
  const inFlight = useRef(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  async function run(action: () => Promise<unknown>, message?: string) {
    if (inFlight.current) return;
    inFlight.current = true;
    setBusy(true); setError(""); setNotice("");
    try { await action(); if (message) setNotice(message); }
    catch (failure) { setError((failure as Error).message); }
    finally { inFlight.current = false; setBusy(false); }
  }
  return { busy, error, notice, run };
}

export function Feedback({ error, notice }: { error?: string; notice?: string }) {
  return <>{error && <p role="alert" className="error">{error}</p>}
    {notice && <p role="status" className="notice">{notice}</p>}</>;
}

export function RemoteStatus({ pending, error, next = "/account", reload }: {
  pending: boolean; error?: ApiError; next?: string; reload?: () => void;
}) {
  if (pending) return <p className="empty" role="status">در حال بارگذاری…</p>;
  if (!error) return null;
  return <div className="panel stack">
    <p className="error" role="alert">{error.message}</p>
    <div>{error.status === 401 ? <Link className="button" href={`/account/login?next=${encodeURIComponent(next)}`}>ورود به حساب</Link>
      : reload && <button className="outline-link" onClick={reload}>تلاش دوباره</button>}</div>
  </div>;
}

export function Pager({ index, next, previous, setPage }: {
  index: number; next: string | null; previous: string | null; setPage: (page: number) => void;
}) {
  if (!next && !previous) return null;
  return <nav className="pagination" aria-label="صفحه‌بندی">
    {previous && <button className="outline-link" onClick={() => setPage(index - 1)}>صفحهٔ قبل</button>}
    <span>{index.toLocaleString("fa-IR")}</span>
    {next && <button className="outline-link" onClick={() => setPage(index + 1)}>صفحهٔ بعد</button>}
  </nav>;
}
