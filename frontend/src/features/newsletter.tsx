"use client";

import { useState } from "react";
import { api } from "../lib/client-api";

export function Newsletter() {
  const [message, setMessage] = useState("");
  const [failed, setFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  return <form className="stack-small form-narrow" onSubmit={async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const email = new FormData(form).get("email");
    setBusy(true);
    try {
      await api("content/newsletter/", "POST", { email });
      setMessage("عضویت شما ثبت شد.");
      setFailed(false);
      form.reset();
    } catch (error) {
      setMessage((error as Error).message);
      setFailed(true);
    } finally {
      setBusy(false);
    }
  }}>
    <label className="field">نشانی ایمیل<input name="email" type="email" dir="ltr" required /></label>
    <div><button className="button" disabled={busy}>عضویت</button></div>
    {message && <p role="status" className={failed ? "error" : "notice"}>{message}</p>}
  </form>;
}
