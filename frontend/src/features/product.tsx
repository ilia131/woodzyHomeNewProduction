"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import { api, ApiError } from "../lib/client-api";
import { number, tomans } from "../lib/format";
import type { Product, Variant } from "../lib/types";

export function ProductControls({ product }: { product: Pick<Product, "name" | "slug" | "sku" | "brand" | "short_description" | "base_price" | "variants" | "images"> }) {
  const first = product.variants.find((variant) => variant.available > 0) ?? product.variants[0];
  const [variantId, setVariantId] = useState<number | undefined>(first?.id);
  const [index, setIndex] = useState(0);
  const [quantity, setQuantity] = useState(1);
  const [notice, setNotice] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const variant = product.variants.find((item) => item.id === variantId);
  const images = product.images.filter((image) => image.image && (!image.variant || image.variant === variantId));
  const activeImage = images[index] ?? images[0];
  const choose = (next: Variant | undefined) => {
    setVariantId(next?.id);
    setIndex(0);
    setQuantity(1);
  };
  return <div className="product-grid">
    <div>
      <div className="detail-image">
        {activeImage ? <Image src={activeImage.image} alt={activeImage.alt || product.name} fill sizes="(max-width: 650px) 95vw, 52vw" unoptimized preload />
          : <div className="material-placeholder" aria-hidden="true" />}
      </div>
      {images.length > 1 && <div className="gallery-thumbs" aria-label="تصاویر محصول">{images.map((image, n) =>
        <button type="button" onClick={() => setIndex(n)} aria-pressed={n === index} key={image.image} aria-label={`تصویر ${number(n + 1)}`}>
          <Image src={image.image} alt="" fill sizes="80px" unoptimized />
        </button>)}</div>}
    </div>
    <section className="panel stack">
      {product.brand && <p className="quiet">{product.brand}</p>}
      {product.short_description && <p>{product.short_description}</p>}
      <p className="quiet">شناسهٔ محصول <bdi>{variant?.sku || product.sku}</bdi></p>
      {product.variants.length > 1 && <label className="field">انتخاب گونه
        <select value={variantId} onChange={(event) => choose(product.variants.find((item) => item.id === Number(event.target.value)))}>
          {product.variants.map((item) => <option key={item.id} value={item.id}>
            {[item.color, item.size, item.material].filter(Boolean).join("، ") || item.sku}{!item.available ? " ـ ناموجود" : ""}
          </option>)}
        </select></label>}
      {variant && <dl className="specs">
        {variant.material && <div><dt>جنس</dt><dd>{variant.material}</dd></div>}
        {variant.color && <div><dt>رنگ</dt><dd>{variant.color}</dd></div>}
        {variant.length_cm > 0 && <div><dt>ابعاد (سانتی‌متر)</dt><dd>
          {number(variant.length_cm)} × {number(variant.width_cm)} × {number(variant.height_cm)}</dd></div>}
        {variant.weight_grams > 0 && <div><dt>وزن</dt><dd>{number(variant.weight_grams)} گرم</dd></div>}
      </dl>}
      <p className="price">
        {variant && variant.unit_price < product.base_price && <del className="quiet">{tomans(product.base_price)} </del>}
        {tomans(variant?.unit_price ?? product.base_price)}
      </p>
      <p className="quiet">{variant?.available ? `${number(variant.available)} عدد موجود` : "ناموجود"}</p>
      {Boolean(variant?.available) && <label className="field">تعداد
        <input min={1} max={Math.min(99, variant?.available ?? 1)} type="number" value={quantity}
          onChange={(event) => setQuantity(Number(event.target.value))} /></label>}
      <p className="quiet">هزینه و زمان ارسال پس از انتخاب نشانی و شیوهٔ ارسال مشخص می‌شود.</p>
      <div className="actions">
        <button className="button" type="button" disabled={busy || !variant?.available || quantity < 1 || !Number.isInteger(quantity)}
          onClick={async () => {
            if (!variant) return;
            setBusy(true); setError(""); setNotice("");
            try {
              await api("cart/", "POST", { variant: variant.id, quantity });
              setNotice("به سبد خرید اضافه شد.");
            } catch (failure) { setError((failure as Error).message); }
            finally { setBusy(false); }
          }}>افزودن به سبد خرید</button>
        <button className="outline-link" type="button" disabled={busy} onClick={async () => {
          setBusy(true); setError(""); setNotice("");
          try {
            await api(`catalog/wishlist/${encodeURIComponent(product.slug)}/`, "PUT");
            setNotice("به علاقه‌مندی‌ها اضافه شد.");
          } catch (failure) { setError(failure instanceof ApiError && failure.status === 401
            ? "برای ذخیرهٔ محصول وارد حساب شوید." : (failure as Error).message); }
          finally { setBusy(false); }
        }}>افزودن به علاقه‌مندی‌ها</button>
      </div>
      {error && <p role="alert" className="error">{error}</p>}
      {notice && <p className="notice" role="status">{notice} <Link className="underline" href="/cart">مشاهدهٔ سبد</Link></p>}
    </section>
  </div>;
}

export function ReviewForm({ slug }: { slug: string }) {
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState<{ message: string; error: boolean }>();
  return <form className="stack" onSubmit={async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = Object.fromEntries(new FormData(form));
    setBusy(true);
    try {
      await api(`catalog/products/${encodeURIComponent(slug)}/reviews/submit/`, "POST", data);
      form.reset();
      setFeedback({ message: "دیدگاه برای بررسی ثبت شد.", error: false });
    } catch (error) {
      setFeedback({ message: (error as Error).message, error: true });
    } finally { setBusy(false); }
  }}>
    <label className="field">امتیاز
      <select name="rating" defaultValue="5">{[5, 4, 3, 2, 1].map((rating) =>
        <option value={rating} key={rating}>{number(rating)} از ۵</option>)}</select>
    </label>
    <label className="field">دیدگاه شما<textarea required maxLength={1000} name="body" /></label>
    <div><button className="button" disabled={busy}>ثبت دیدگاه</button></div>
    {feedback && <p role="status" className={feedback.error ? "error" : "notice"}>{feedback.message}</p>}
  </form>;
}
