"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent } from "react";
import { api } from "../lib/client-api";
import { Feedback, useAction } from "./state";

export type AuthMode = "login" | "register" | "recover" | "reset";

export function AuthScreen({ mode, next, uid, token }: { mode: AuthMode; next: string; uid?: string; token?: string }) {
  const router = useRouter();
  const action = useAction();
  const label = { login: "ورود", register: "ثبت نام", recover: "دریافت پیوند بازیابی", reset: "ذخیرهٔ گذرواژه" }[mode];
  const nextQuery = next !== "/account" ? `?next=${encodeURIComponent(next)}` : "";
  const editingPassword = mode !== "recover";
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const values = Object.fromEntries(new FormData(event.currentTarget));
    void action.run(async () => {
      if (mode === "recover") {
        await api("auth/password/reset/", "POST", values);
      } else if (mode === "reset") {
        await api("auth/password/confirm/", "POST", { ...values, uid, token });
      } else {
        await api(`auth/${mode}/`, "POST", values);
        router.replace(next);
      }
    }, mode === "recover" ? "در صورت فعال بودن بازیابی، پیوند به ایمیل حساب ارسال می‌شود."
      : mode === "reset" ? "گذرواژه تغییر کرد. اکنون وارد حساب شوید." : undefined);
  }
  if (mode === "reset" && (!uid || !token)) return <p className="empty">پیوند بازیابی معتبر نیست.</p>;
  return <section className="panel stack form-narrow">
    <form className="stack" onSubmit={submit} aria-busy={action.busy}>
      {mode === "register" && <label className="field">نام و نام خانوادگی<input name="name" autoComplete="name" maxLength={150} required /></label>}
      {mode !== "reset" && <label className="field">شمارهٔ همراه<input name="phone" type="tel" dir="ltr" autoComplete="tel" maxLength={32} required /></label>}
      {editingPassword && <label className="field">گذرواژه<input name="password" type="password" dir="ltr"
        autoComplete={mode === "login" ? "current-password" : "new-password"} maxLength={128} required /></label>}
      <button className="button" disabled={action.busy}>{action.busy ? "در حال ارسال…" : label}</button>
    </form>
    <Feedback error={action.error} notice={action.notice} />
    <div className="actions">
      {mode !== "login" && <Link className="outline-link" href={`/account/login${nextQuery}`}>ورود به حساب</Link>}
      {mode === "login" && <><Link className="outline-link" href={`/account/register${nextQuery}`}>ساخت حساب</Link>
        <Link href="/account/recover" className="underline">بازیابی گذرواژه</Link></>}
    </div>
  </section>;
}
