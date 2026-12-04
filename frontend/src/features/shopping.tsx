"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api } from "../lib/client-api";
import { jalali, number, tomans } from "../lib/format";
import type { Address, Cart, Order, Page, Payment, Provider, Quote } from "../lib/types";
import { Feedback, Pager, RemoteStatus, useAction, useRemote } from "./state";

function Totals({ subtotal, discount, total, shipping }: {
  subtotal: number; discount: number; total: number; shipping?: number | null;
}) {
  return <dl className="totals">
    <div><dt>جمع کالاها</dt><dd>{tomans(subtotal)}</dd></div>
    {discount > 0 && <div><dt>تخفیف</dt><dd>{tomans(discount)}</dd></div>}
    {shipping !== undefined && <div><dt>هزینهٔ ارسال</dt><dd>{shipping === null ? "در انتظار برآورد" : tomans(shipping)}</dd></div>}
    <div><dt>جمع سفارش</dt><dd>{tomans(total)}</dd></div>
  </dl>;
}

export function CartScreen() {
  const cart = useRemote<Cart>("cart/");
  const action = useAction();
  if (!cart.data || cart.failure) return <RemoteStatus pending={cart.pending} error={cart.failure} reload={cart.reload} next="/cart" />;
  if (!cart.data.lines.length) return <div className="panel stack"><p>سبد خرید شما خالی است.</p>
    <div><Link className="button" href="/products">دیدن محصولات</Link></div></div>;
  const update = (variant: number, quantity: number) => action.run(async () => {
    cart.setData(await api<Cart>("cart/", "PUT", { variant, quantity }));
  });
  return <div className="shop-grid">
    <div className="panel stack">
      <ul className="entries">{cart.data.lines.map((line) => <li className="entry" key={line.variant}>
        <div><Link className="underline" href={`/products/${line.slug}`}>{line.name}</Link>
          <p className="quiet"><bdi>{line.sku}</bdi> · {tomans(line.unit_price)}</p></div>
        <form className="actions" key={`${line.variant}:${line.quantity}`} onSubmit={(event) => {
          event.preventDefault();
          void update(line.variant, Number(new FormData(event.currentTarget).get("quantity")));
        }}>
          <label className="field">تعداد<input type="number" name="quantity" min={1} max={99} defaultValue={line.quantity} required /></label>
          <button className="outline-link" disabled={action.busy}>به‌روزرسانی</button>
          <button className="outline-link" type="button" disabled={action.busy} onClick={() => void update(line.variant, 0)}>حذف</button>
        </form>
      </li>)}</ul>
      <Feedback error={action.error} notice={action.notice} />
    </div>
    <aside className="panel stack">
      <h2>خلاصهٔ سبد</h2><Totals {...cart.data} />
      <form className="stack-small" key={cart.data.coupon} onSubmit={(event) => {
        event.preventDefault();
        const code = String(new FormData(event.currentTarget).get("code") ?? "").trim();
        void action.run(async () => { cart.setData(await api<Cart>("cart/coupon/", "PUT", { code })); }, "سبد به‌روز شد.");
      }}>
        <label className="field">کد تخفیف<input name="code" defaultValue={cart.data.coupon} maxLength={32} dir="ltr" /></label>
        <div className="actions"><button className="outline-link" disabled={action.busy}>اعمال کد</button>
          {cart.data.coupon && <button className="outline-link" type="button" disabled={action.busy}
            onClick={() => void action.run(async () => { cart.setData(await api<Cart>("cart/coupon/", "PUT", { code: "" })); })}>حذف کد</button>}</div>
      </form>
      <Link className="button" href="/checkout">ادامهٔ خرید</Link>
    </aside>
  </div>;
}

export function CheckoutScreen() {
  const router = useRouter();
  const addresses = useRemote<Address[]>("addresses/");
  const cart = useRemote<Cart>("cart/");
  const [address, setAddress] = useState("");
  const [method, setMethod] = useState("");
  const [quotes, setQuotes] = useState<Quote[]>();
  const [key, setKey] = useState<string>();
  const action = useAction();
  if (!addresses.data || addresses.failure) return <RemoteStatus pending={addresses.pending} error={addresses.failure} next="/checkout" reload={addresses.reload} />;
  if (!cart.data || cart.failure) return <RemoteStatus pending={cart.pending} error={cart.failure} next="/checkout" reload={cart.reload} />;
  if (!cart.data.lines.length) return <p className="empty">سبد خرید شما خالی است.</p>;
  const selected = quotes?.find((quote) => quote.code === method);
  return <div className="shop-grid">
    <div className="stack">
      <section className="panel stack">
        <h2>نشانی ارسال</h2>
        {addresses.data.length ? <label className="field">نشانی تحویل
          <select value={address} onChange={(event) => {
            setAddress(event.target.value); setQuotes(undefined); setMethod(""); setKey(undefined);
          }}>
            <option value="">انتخاب نشانی</option>
            {addresses.data.map((item) => <option key={item.id} value={item.id}>{item.recipient}، {item.city}، {item.line}</option>)}
          </select>
        </label> : <p>نشانی ارسال ثبت نشده است.</p>}
        <div className="actions">
          <Link className="outline-link" href="/account/addresses?next=%2Fcheckout">مدیریت نشانی‌ها</Link>
          <button className="button" disabled={!address || action.busy} onClick={() => void action.run(async () => {
            setMethod(""); setQuotes(undefined);
            setQuotes(await api<Quote[]>("shipping/quotes/", "POST", { address: Number(address) }));
          })}>نمایش روش‌های ارسال</button>
        </div>
      </section>
      {quotes && <section className="panel stack"><h2>روش ارسال</h2>
        {!quotes.length && <p>روش ارسالی برای این سبد و نشانی در دسترس نیست.</p>}
        {quotes.map((quote) => <label className="entry" key={quote.code}>
          <span><input type="radio" name="shipping" value={quote.code} checked={method === quote.code}
            onChange={() => { setMethod(quote.code); setKey(undefined); }} /> {quote.name} · حدود {number(quote.estimated_days)} روز</span>
          <strong>{quote.amount === null ? "برآورد دستی" : tomans(quote.amount)}</strong>
        </label>)}
      </section>}
      <Feedback error={action.error} notice={action.notice} />
    </div>
    <aside className="panel stack">
      <h2>خلاصهٔ سفارش</h2>
      {cart.data.lines.map((line) => <p key={line.variant}>{line.name} × {number(line.quantity)}</p>)}
      <Totals subtotal={cart.data.subtotal} discount={cart.data.discount}
        total={cart.data.total + (selected?.amount ?? 0)} shipping={selected?.amount} />
      <button className="button" disabled={action.busy || !selected || !address} onClick={() => {
        const checkoutKey = key ?? crypto.randomUUID();
        setKey(checkoutKey);
        void action.run(async () => {
          const order = await api<Order>("checkout/", "POST", { address: Number(address), key: checkoutKey, shipping_method: method });
          router.push(order.status === "AWAITING_PAYMENT" ? `/payment/select?order=${order.number}` : `/orders/${order.number}`);
        });
      }}>{selected?.amount === null ? "ثبت درخواست برآورد" : "ثبت سفارش و انتخاب پرداخت"}</button>
    </aside>
  </div>;
}

export function OrdersScreen() {
  const [page, setPage] = useState(1);
  const orders = useRemote<Page<Order>>(`orders/?page=${page}`);
  if (!orders.data || orders.failure) return <RemoteStatus pending={orders.pending} error={orders.failure} next="/orders" reload={orders.reload} />;
  if (!orders.data.results.length) return <p className="empty">سفارشی ثبت نشده است.</p>;
  return <section className="panel">
    <ul className="entries">{orders.data.results.map((order) => <li className="entry" key={order.number}>
      <div><Link className="underline" href={`/orders/${order.number}`}>سفارش <bdi>{order.number.slice(0, 8)}</bdi></Link>
        <p className="quiet">{jalali(order.created_at)} · {order.status_label}</p></div>
      <strong>{tomans(order.total)}</strong>
    </li>)}</ul>
    <Pager index={page} next={orders.data.next} previous={orders.data.previous} setPage={setPage} />
  </section>;
}

export function OrderScreen({ number: orderNumber, trackingOnly = false }: { number: string; trackingOnly?: boolean }) {
  const remote = useRemote<Order>(`orders/${encodeURIComponent(orderNumber)}/`);
  const action = useAction();
  const order = remote.data;
  if (!order || remote.failure) return <RemoteStatus pending={remote.pending} error={remote.failure}
    next={`/orders/${orderNumber}`} reload={remote.reload} />;
  const shipment = order.shipment;
  const tracking = <section className="panel stack">
    <h2>وضعیت ارسال</h2>
    {shipment ? <>
      <p>{shipment.method_name} · {shipment.status_label}</p>
      <p className="quiet">زمان تقریبی ارسال پس از آماده‌سازی، {number(shipment.estimated_days)} روز</p>
      {shipment.tracking_number && <p>شمارهٔ پیگیری <bdi>{shipment.tracking_number}</bdi></p>}
      <ol className="entries">{shipment.events.map((event, index) => <li className="entry" key={index}>
        <span>{event.status_label}</span><time dateTime={event.created_at}>{jalali(event.created_at)}</time>
      </li>)}</ol>
    </> : <p className="quiet">اطلاعات ارسال هنوز ثبت نشده است.</p>}
  </section>;
  if (trackingOnly) return tracking;
  return <div className="shop-grid">
    <div className="stack">
      <section className="panel stack">
        <h2>اقلام سفارش</h2><p>{order.status_label} · {jalali(order.created_at)}</p>
        <p className="quiet">شمارهٔ سفارش <bdi>{order.number}</bdi></p>
        <ul className="entries">{order.lines.map((line, index) => <li className="entry" key={index}>
          <span>{line.product_snapshot.name} × {number(line.quantity)}</span>
          <strong>{tomans(line.quantity * line.unit_price)}</strong></li>)}</ul>
      </section>
      {tracking}
    </div>
    <aside className="panel stack">
      <h2>جزئیات سفارش</h2>
      <p>{order.shipping_address.recipient}، {order.shipping_address.city}، {order.shipping_address.line}</p>
      <Totals subtotal={order.subtotal} discount={order.discount} total={order.total}
        shipping={order.status === "PENDING" ? null : order.shipping_cost} />
      <div className="actions">
        {order.status === "AWAITING_PAYMENT" && <Link className="button" href={`/payment/select?order=${order.number}`}>پرداخت سفارش</Link>}
        {["PENDING", "AWAITING_PAYMENT"].includes(order.status) && <button className="outline-link" disabled={action.busy}
          onClick={() => void action.run(async () => {
            if (!window.confirm("این سفارش لغو شود؟")) return;
            remote.setData(await api<Order>(`orders/${order.number}/cancel/`, "POST"));
          })}>لغو سفارش</button>}
        <Link className="outline-link" href={`/orders/${order.number}/tracking`}>پیگیری ارسال</Link>
      </div>
      <Feedback error={action.error} notice={action.notice} />
    </aside>
  </div>;
}

export function PaymentSelection({ orderNumber }: { orderNumber: string }) {
  const order = useRemote<Order>(`orders/${encodeURIComponent(orderNumber)}/`);
  const methods = useRemote<Provider[]>("payments/methods/");
  const [method, setMethod] = useState("");
  const [key, setKey] = useState<string>();
  const action = useAction();
  if (!order.data || order.failure) return <RemoteStatus pending={order.pending} error={order.failure}
    next={`/payment/select?order=${orderNumber}`} reload={order.reload} />;
  if (!methods.data || methods.failure) return <RemoteStatus pending={methods.pending} error={methods.failure} reload={methods.reload} />;
  const numberValue = order.data.number;
  return <section className="panel stack form-narrow">
    <p>مبلغ سفارش <strong>{tomans(order.data.total)}</strong></p>
    {order.data.status !== "AWAITING_PAYMENT" ? <p>این سفارش در وضعیت قابل پرداخت قرار ندارد.</p> :
      !methods.data.length ? <p>روش پرداخت فعالی برای این سفارش در دسترس نیست.</p> : <>
        {methods.data.map((item) => <label key={item.code} className="entry"><span>
          <input type="radio" name="method" value={item.code} checked={method === item.code}
            onChange={() => { setMethod(item.code); setKey(undefined); }} /> {item.name}</span></label>)}
        <button className="button" disabled={action.busy || !method} onClick={() => {
          const paymentKey = key ?? crypto.randomUUID();
          setKey(paymentKey);
          void action.run(async () => {
            const payment = await api<Payment>("payments/start/", "POST", { order: numberValue, provider: method, key: paymentKey });
            if (payment.checkout_url) {
              const url = new URL(payment.checkout_url);
              if (url.protocol !== "https:") throw new Error("نشانی درگاه پرداخت معتبر نیست.");
              window.location.assign(url);
            } else {
              if (payment.status === "FAILED") setKey(undefined);
              throw new Error(payment.status === "FAILED" ? "آغاز پرداخت انجام نشد. دوباره تلاش کنید." : payment.status_label);
            }
          });
        }}>ورود به درگاه</button>
      </>}
    <Link className="outline-link" href={`/orders/${numberValue}`}>بازگشت به سفارش</Link>
    <Feedback error={action.error} />
  </section>;
}

export function PaymentResult({ reference }: { reference: string }) {
  const result = useRemote<Payment>(`payments/${encodeURIComponent(reference)}/`);
  if (!result.data || result.failure) return <RemoteStatus pending={result.pending} error={result.failure}
    next={`/payment/result?reference=${reference}`} reload={result.reload} />;
  return <section className="panel stack form-narrow">
    <h2>{result.data.status_label}</h2>
    <p>مبلغ {tomans(result.data.amount)}</p>
    {result.data.verified_at && <p>تاریخ تأیید {jalali(result.data.verified_at)}</p>}
    <div className="actions">
      <Link className="button" href={`/orders/${result.data.order}`}>مشاهدهٔ سفارش</Link>
      {result.data.status !== "SUCCEEDED" && <button className="outline-link" onClick={result.reload}>به‌روزرسانی وضعیت</button>}
    </div>
  </section>;
}
