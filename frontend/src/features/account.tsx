"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "../lib/client-api";
import { jalali, tomans } from "../lib/format";
import type { Address, Page, Payment, Product, Profile } from "../lib/types";
import { Feedback, Pager, RemoteStatus, useAction, useRemote } from "./state";

function dataFrom(form: HTMLFormElement) {
  return Object.fromEntries(new FormData(form));
}

export function AccountScreen() {
  const profile = useRemote<Profile>("auth/profile/");
  const profileAction = useAction();
  const passwordAction = useAction();
  const router = useRouter();
  if (!profile.data || profile.failure) return <RemoteStatus pending={profile.pending} error={profile.failure} reload={profile.reload} />;
  return <>
    <nav className="account-links" aria-label="حساب کاربری">
      <Link className="outline-link" href="/account/addresses">نشانی‌ها</Link>
      <Link className="outline-link" href="/orders">سفارش‌ها</Link>
      <Link className="outline-link" href="/account/payments">پرداخت‌ها</Link>
      <Link className="outline-link" href="/wishlist">علاقه‌مندی‌ها</Link>
    </nav>
    <div className="shop-grid">
      <section className="panel stack">
        <h2>مشخصات حساب</h2>
        <p>شمارهٔ همراه <bdi>{profile.data.phone}</bdi></p>
        <form className="stack" onSubmit={(event) => {
          event.preventDefault();
          const values = dataFrom(event.currentTarget);
          void profileAction.run(async () => { profile.setData(await api<Profile>("auth/profile/", "PATCH", values)); }, "مشخصات ذخیره شد.");
        }}>
          <label className="field">نام<input autoComplete="name" name="name" defaultValue={profile.data.name} maxLength={150} /></label>
          <label className="field">ایمیل<input autoComplete="email" type="email" dir="ltr" name="email" defaultValue={profile.data.email} /></label>
          <label className="field">گذرواژهٔ کنونی برای تغییر ایمیل<input name="current_password" type="password"
            dir="ltr" autoComplete="current-password" maxLength={128} /></label>
          {profile.data.email && <p className="quiet">{profile.data.email_verified ? "ایمیل تأیید شده است." : "ایمیل هنوز تأیید نشده است."}</p>}
          <div className="actions"><button className="button" disabled={profileAction.busy}>ذخیره</button>
            {profile.data.email && !profile.data.email_verified && <button className="outline-link" type="button"
              disabled={profileAction.busy} onClick={() => void profileAction.run(
                () => api("auth/email/verify/", "POST"), "پیوند تأیید ارسال شد.",
              )}>ارسال پیوند تأیید</button>}
            <button className="outline-link" type="button" disabled={profileAction.busy} onClick={() => void profileAction.run(async () => {
              await api("auth/logout/", "POST");
              router.replace("/"); router.refresh();
            })}>خروج از حساب</button></div>
        </form>
        <Feedback error={profileAction.error} notice={profileAction.notice} />
      </section>
      <section className="panel stack">
        <h2>تغییر گذرواژه</h2>
        <form className="stack" onSubmit={(event) => {
          event.preventDefault();
          const form = event.currentTarget;
          const values = dataFrom(form);
          void passwordAction.run(async () => { await api("auth/password/change/", "POST", values); form.reset(); }, "گذرواژه تغییر کرد.");
        }}>
          <label className="field">گذرواژهٔ کنونی<input name="current" dir="ltr" type="password" maxLength={128} autoComplete="current-password" required /></label>
          <label className="field">گذرواژهٔ تازه<input name="password" dir="ltr" type="password" maxLength={128} autoComplete="new-password" required /></label>
          <div><button className="button" disabled={passwordAction.busy}>تغییر گذرواژه</button></div>
        </form>
        <Feedback error={passwordAction.error} notice={passwordAction.notice} />
      </section>
    </div>
  </>;
}

export function AddressesScreen({ next }: { next?: string }) {
  const addresses = useRemote<Address[]>("addresses/");
  const [selected, setSelected] = useState<Address>();
  const action = useAction();
  if (!addresses.data || addresses.failure) return <RemoteStatus pending={addresses.pending} error={addresses.failure}
    next={`/account/addresses${next ? `?next=${encodeURIComponent(next)}` : ""}`} reload={addresses.reload} />;
  return <div className="shop-grid">
    <section className="panel stack">
      <h2>نشانی‌های ذخیره‌شده</h2>
      {!addresses.data.length && <p className="quiet">نشانی ثبت نشده است.</p>}
      <ul className="entries">{addresses.data.map((address) => <li className="entry" key={address.id}>
        <div><strong>{address.recipient}</strong><p>{address.province}، {address.city}، {address.line}</p></div>
        <div className="actions"><button className="outline-link" onClick={() => setSelected(address)}>ویرایش</button>
          <button className="outline-link" disabled={action.busy} onClick={() => void action.run(async () => {
            if (!window.confirm("این نشانی حذف شود؟")) return;
            await api(`addresses/${address.id}/`, "DELETE");
            if (selected?.id === address.id) setSelected(undefined);
            await addresses.reload();
          })}>حذف</button></div>
      </li>)}</ul>
      {next && <div><Link className="button" href={next}>بازگشت به خرید</Link></div>}
    </section>
    <section className="panel stack"><h2>{selected ? "ویرایش نشانی" : "افزودن نشانی"}</h2>
      <form className="stack" key={selected?.id ?? "new"} onSubmit={(event) => {
        event.preventDefault();
        const form = event.currentTarget;
        const values = dataFrom(form);
        void action.run(async () => {
          await api(selected ? `addresses/${selected.id}/` : "addresses/", selected ? "PATCH" : "POST", values);
          form.reset();
          setSelected(undefined);
          await addresses.reload();
        }, "نشانی ذخیره شد.");
      }}>
        <label className="field">نام گیرنده<input name="recipient" defaultValue={selected?.recipient} maxLength={150} required /></label>
        <label className="field">شمارهٔ همراه گیرنده<input name="phone" type="tel" dir="ltr" defaultValue={selected?.phone} maxLength={11} required /></label>
        <label className="field">استان<input name="province" defaultValue={selected?.province} maxLength={80} required /></label>
        <label className="field">شهر<input name="city" defaultValue={selected?.city} maxLength={80} required /></label>
        <label className="field">کد پستی<input name="postal_code" dir="ltr" inputMode="numeric" defaultValue={selected?.postal_code} maxLength={10} required /></label>
        <label className="field">نشانی کامل<textarea name="line" maxLength={400} defaultValue={selected?.line} required /></label>
        <div className="actions"><button className="button" disabled={action.busy}>ذخیرهٔ نشانی</button>
          {selected && <button type="button" className="outline-link" onClick={() => setSelected(undefined)}>نشانی تازه</button>}</div>
      </form>
      <Feedback error={action.error} notice={action.notice} />
    </section>
  </div>;
}

export function PaymentsScreen() {
  const [page, setPage] = useState(1);
  const remote = useRemote<Page<Payment>>(`payments/history/?page=${page}`);
  if (!remote.data || remote.failure) return <RemoteStatus pending={remote.pending} error={remote.failure}
    next="/account/payments" reload={remote.reload} />;
  return <section className="panel stack">
    {!remote.data.results.length && <p>پرداختی ثبت نشده است.</p>}
    <ul className="entries">{remote.data.results.map((payment) => <li className="entry" key={payment.reference}>
      <div><Link className="underline" href={`/payment/result?reference=${payment.reference}`}>{payment.status_label}</Link>
        {payment.verified_at && <p className="quiet">{jalali(payment.verified_at)}</p>}</div>
      <strong>{tomans(payment.amount)}</strong>
    </li>)}</ul>
    <Pager index={page} next={remote.data.next} previous={remote.data.previous} setPage={setPage} />
  </section>;
}

export function WishlistScreen() {
  const [page, setPage] = useState(1);
  const remote = useRemote<Page<Product>>(`catalog/wishlist/?page=${page}`);
  const action = useAction();
  if (!remote.data || remote.failure) return <RemoteStatus pending={remote.pending} error={remote.failure} next="/wishlist" reload={remote.reload} />;
  if (!remote.data.results.length) return <p className="empty">علاقه‌مندی ذخیره‌شده‌ای وجود ندارد.</p>;
  return <section className="panel stack"><ul className="entries">{remote.data.results.map((product) =>
    <li className="entry" key={product.slug}><Link className="underline" href={`/products/${product.slug}`}>{product.name}</Link>
      <button className="outline-link" disabled={action.busy} onClick={() => void action.run(async () => {
        await api(`catalog/wishlist/${encodeURIComponent(product.slug)}/`, "DELETE");
        if (remote.data?.results.length === 1 && page > 1) setPage(page - 1);
        else await remote.reload();
      })}>حذف</button></li>)}</ul>
    <Feedback error={action.error} />
    <Pager index={page} next={remote.data.next} previous={remote.data.previous} setPage={setPage} />
  </section>;
}


export function EmailVerificationScreen({ token }: { token: string }) {
  const action = useAction();
  if (!token) return <p className="empty">پیوند تأیید ایمیل معتبر نیست.</p>;
  return <section className="panel stack form-narrow">
    <button className="button" disabled={action.busy || Boolean(action.notice)} onClick={() => void action.run(
      () => api("auth/email/confirm/", "POST", { token }), "ایمیل شما تأیید شد.",
    )}>تأیید ایمیل</button>
    <Feedback error={action.error} notice={action.notice} />
    <Link className="outline-link" href="/account">بازگشت به حساب کاربری</Link>
  </section>;
}
