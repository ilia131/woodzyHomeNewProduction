import Image from "next/image";
import Link from "next/link";
import type { ReactNode } from "react";
import { tomans } from "../lib/format";
import { jsonLd } from "../lib/seo";
import { mediaPath } from "../lib/store";
import type { Article, Category, ProductCard } from "../lib/types";

export function StoreImage({ source, alt, sizes = "(max-width: 700px) 90vw, 32vw", priority = false }: {
  source?: string | null; alt: string; sizes?: string; priority?: boolean;
}) {
  const path = mediaPath(source);
  if (!path) return <div className="material-placeholder" aria-hidden="true" />;
  return <Image src={path} alt={alt} fill sizes={sizes} unoptimized preload={priority} />;
}

export function Header() {
  return <header className="site-header">
    <div className="shell header-row">
      <Link className="wordmark" href="/" aria-label="خانه اکسوریا، صفحهٔ نخست">خانه<span>اکسوریا</span></Link>
      <form className="search" action="/search" role="search">
        <label className="sr-only" htmlFor="search">جست‌وجوی محصولات</label>
        <input id="search" name="q" placeholder="جست‌وجوی محصولات" type="search" maxLength={100} />
        <button type="submit">جست‌وجو</button>
      </form>
      <div className="utilities">
        <Link href="/account">حساب کاربری</Link>
        <Link href="/cart" className="outline-link">سبد خرید</Link>
      </div>
    </div>
    <nav className="shell nav-row" aria-label="منوی اصلی">
      <Link href="/products">همهٔ محصولات</Link>
      <Link href="/categories">دسته‌بندی‌ها</Link>
      <Link href="/blog">مجلهٔ خانه</Link>
      <Link href="/about">دربارهٔ ما</Link>
    </nav>
  </header>;
}

export function Footer() {
  return <footer className="site-footer"><div className="shell footer-row">
    <div><Link className="wordmark" href="/">خانه<span>اکسوریا</span></Link>
      <p>فروشگاه مبلمان و لوازم خانه</p>
    </div>
    <nav aria-label="راهنمای خرید">
      <Link href="/faq">پرسش‌های متداول</Link><Link href="/shipping-policy">شرایط ارسال</Link>
      <Link href="/return-policy">رویهٔ بازگشت</Link><Link href="/contact">تماس با ما</Link>
    </nav>
    <nav aria-label="اطلاعات فروشگاه">
      <Link href="/about">دربارهٔ ما</Link><Link href="/privacy-policy">حریم خصوصی</Link>
      <Link href="/terms">شرایط استفاده</Link>
    </nav>
  </div></footer>;
}

export function PageHeading({ title, description, trail }: { title: string; description?: string; trail?: string }) {
  return <header className="page-heading">
    <nav className="crumbs" aria-label="مسیر صفحه"><Link href="/">خانه</Link>{trail && <span>{trail}</span>}</nav>
    <h1>{title}</h1>{description && <p>{description}</p>}
  </header>;
}

export function CatalogCards({ products }: { products: ProductCard[] }) {
  if (!products.length) return <p className="empty">محصولی پیدا نشد.</p>;
  return <div className="card-grid">{products.map((product) => {
    const image = product.images[0];
    const sellable = product.variants.filter((variant) => variant.available > 0);
    const variants = sellable.length ? sellable : product.variants;
    const min = variants.length ? Math.min(...variants.map((variant) => variant.unit_price)) : product.base_price;
    const varies = variants.some((variant) => variant.unit_price > min);
    return <article className="product-card" key={product.slug}>
      <Link href={`/products/${product.slug}`} prefetch={false}>
        <div className="tile-image"><StoreImage source={image?.image} alt={image?.alt || product.name} /></div>
        <div className="tile-copy">
          {product.brand && <p className="quiet">{product.brand}</p>}
          <h3>{product.name}</h3>
          {sellable.length ? <p className="price">{varies && "از "}{tomans(min)}</p> : <p className="quiet">ناموجود</p>}
        </div>
      </Link>
    </article>;
  })}</div>;
}

export function CategoryCards({ categories }: { categories: Category[] }) {
  if (!categories.length) return <p className="empty">دسته‌بندی منتشر نشده است.</p>;
  return <div className="card-grid">{categories.map((category) =>
    <Link className="category-card" href={`/categories/${category.slug}`} prefetch={false} key={category.slug}>
      {category.image && <div className="tile-image"><StoreImage source={category.image} alt={category.name} /></div>}
      <span>{category.name}</span><span aria-hidden="true">←</span>
    </Link>)}</div>;
}

export function ArticleCards({ articles }: { articles: Article[] }) {
  if (!articles.length) return <p className="empty">مطلبی منتشر نشده است.</p>;
  return <div className="card-grid">{articles.map((article) =>
    <article className="product-card" key={article.slug}><Link href={`/blog/${article.slug}`} prefetch={false}>
      <div className="tile-image"><StoreImage source={article.image} alt={article.title} /></div>
      <div className="tile-copy"><p className="quiet">{article.topic}</p><h3>{article.title}</h3>
        <p>{article.summary}</p></div>
    </Link></article>)}</div>;
}

export function SectionHeading({ children, href, label }: { children: ReactNode; href?: string; label?: string }) {
  return <div className="section-heading"><h2>{children}</h2>{href && label && <Link href={href}>{label} ←</Link>}</div>;
}

export function StructuredData({ values }: { values: Array<object | null> }) {
  return <>{values.filter((value): value is object => Boolean(value)).map((value, index) =>
    <script key={index} type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd(value) }} />
  )}</>;
}

export function Pagination({ page, next, previous, path, filters = {} }: {
  page: number; next: string | null; previous: string | null; path: string; filters?: Record<string, string>;
}) {
  if (!next && !previous) return null;
  const link = (target: number) => `${path}?${new URLSearchParams({ ...filters, page: String(target) })}`;
  return <nav className="pagination" aria-label="صفحه‌بندی">
    {previous && <Link className="outline-link" href={link(page - 1)}>صفحهٔ قبل</Link>}
    <span>{page.toLocaleString("fa-IR")}</span>
    {next && <Link className="outline-link" href={link(page + 1)}>صفحهٔ بعد</Link>}
  </nav>;
}

function inlineMarkdown(text: string) {
  return text.split(/(\*\*[^*]+\*\*|\*[^*]+\*)/g).map((part, index) => {
    if (part.startsWith("**") && part.endsWith("**")) return <strong key={index}>{part.slice(2, -2)}</strong>;
    if (part.startsWith("*") && part.endsWith("*")) return <em key={index}>{part.slice(1, -1)}</em>;
    return part;
  });
}

export function ArticleBody({ body }: { body: string }) {
  return <div className="prose-fa">{body.split(/\n\s*\n/).filter(Boolean).map((block, index) => {
    if (block.startsWith("## ")) return <h2 key={index}>{inlineMarkdown(block.slice(3))}</h2>;
    const lines = block.split("\n");
    if (lines.every((line) => line.startsWith("- "))) return <ul key={index}>{lines.map(
      (line, lineIndex) => <li key={lineIndex}>{inlineMarkdown(line.slice(2))}</li>,
    )}</ul>;
    return <p key={index}>{inlineMarkdown(block)}</p>;
  })}</div>;
}
