import Link from "next/link";
import { ArticleBody, CatalogCards, PageHeading, SectionHeading, StructuredData } from "../../../components/shop";
import { ProductControls, ReviewForm } from "../../../features/product";
import { jalali, number } from "../../../lib/format";
import { breadcrumbs, editorialSchema, pageMetadata, resolveMissing } from "../../../lib/seo";
import { mediaPath, readApi, routeSegment, siteUrl } from "../../../lib/store";
import type { Page, Product, ProductCard, Review } from "../../../lib/types";

type Props = { params: Promise<{ slug: string }> };

async function load(slug: string) {
  return await readApi<Product>(`catalog/products/${encodeURIComponent(slug)}/`) ?? await resolveMissing(`/products/${slug}`);
}

export async function generateMetadata({ params }: Props) {
  const slug = routeSegment((await params).slug);
  const product = await load(slug);
  return pageMetadata(`/products/${slug}`, product.name, product.short_description, product.images[0]?.image);
}

export default async function ProductPage({ params }: Props) {
  const slug = routeSegment((await params).slug);
  const product = await load(slug);
  const path = `/products/${slug}`;
  const [related, reviews, schema] = await Promise.all([
    readApi<Page<ProductCard>>(`catalog/products/?view=card&limit=5&category=${encodeURIComponent(product.category)}`),
    readApi<Page<Review>>(`catalog/products/${encodeURIComponent(slug)}/reviews/`),
    editorialSchema(path),
  ]);
  const images = product.images.flatMap((image) => {
    const url = mediaPath(image.image);
    return url ? [{ ...image, image: url }] : [];
  });
  const markup = {
    "@context": "https://schema.org", "@type": "Product", name: product.name, sku: product.sku,
    description: product.short_description || product.description,
    image: images.map((image) => new URL(image.image, siteUrl).toString()),
    ...(product.brand ? { brand: { "@type": "Brand", name: product.brand } } : {}),
    offers: product.variants.map((variant) => ({
      "@type": "Offer", price: variant.unit_price * 10, priceCurrency: "IRR",
      availability: `https://schema.org/${variant.available ? "InStock" : "OutOfStock"}`,
      url: new URL(path, siteUrl).toString(), sku: variant.sku,
    })),
  };
  const similar = related?.results.filter((item) => item.slug !== slug).slice(0, 4) ?? [];
  return <div className="shell page-space section-stack">
    <StructuredData values={[markup,
      breadcrumbs([{ name: "خانه", path: "/" }, { name: "محصولات", path: "/products" }, { name: product.name, path }]), schema]} />
    <PageHeading title={product.name} trail="محصولات" />
    <ProductControls product={{ name: product.name, slug: product.slug, sku: product.sku, brand: product.brand,
      short_description: product.short_description, base_price: product.base_price, variants: product.variants, images }} />
    {(product.description || product.specifications.length > 0) && <section className="panel stack">
      <SectionHeading>معرفی و مشخصات</SectionHeading>
      {product.description && <ArticleBody body={product.description} />}
      <dl className="specs">{product.specifications.map(({ name, value }) => <div key={name}><dt>{name}</dt><dd>{value}</dd></div>)}</dl>
    </section>}
    <section className="panel stack">
      <SectionHeading>دیدگاه خریداران</SectionHeading>
      {reviews?.results.length ? <ul className="entries">{reviews.results.map((review, index) => <li key={index} className="entry">
        <div><strong>{review.author}</strong><p>{review.body}</p></div>
        <p className="quiet">{number(review.rating)} از ۵ · {jalali(review.created_at)}</p></li>)}</ul>
        : <p className="quiet">دیدگاهی منتشر نشده است.</p>}
      <details><summary>نوشتن دیدگاه</summary><ReviewForm slug={slug} /></details>
    </section>
    {Boolean(similar.length) && <section><SectionHeading>محصولات مرتبط</SectionHeading><CatalogCards products={similar} /></section>}
    <p><Link className="outline-link" href={`/categories/${product.category}`}>مشاهدهٔ دسته‌بندی ←</Link></p>
  </div>;
}
