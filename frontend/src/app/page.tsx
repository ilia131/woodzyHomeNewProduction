import Link from "next/link";
import { ArticleCards, CatalogCards, CategoryCards, SectionHeading, StoreImage, StructuredData } from "../components/shop";
import { Newsletter } from "../features/newsletter";
import { editorialSchema, pageMetadata } from "../lib/seo";
import { localPath, readApi, siteUrl } from "../lib/store";
import type { Article, Category, Page, ProductCard, Section } from "../lib/types";

export const dynamic = "force-dynamic";

export function generateMetadata() {
  return pageMetadata("/", "خانه اکسوریا", "فروشگاه مبلمان و لوازم خانه");
}

export default async function Home() {
  const [sections, categories, products, schema] = await Promise.all([
    readApi<Section[]>("content/homepage/?view=card"),
    readApi<Category[]>("catalog/categories/"),
    readApi<Page<ProductCard>>("catalog/products/?view=card&limit=4"),
    editorialSchema("/"),
  ]);
  const hero = sections?.find((section) => section.kind === "hero");
  const heroHref = localPath(hero?.link) ?? "/products";
  const features = sections?.filter((section) => section.kind !== "hero") ?? [];
  const articles = features.some((section) => section.kind === "blog")
    ? await readApi<Page<Article>>("content/articles/") : null;
  return <div className="shell page-space section-stack">
    <StructuredData values={[{ "@context": "https://schema.org", "@type": "Organization", name: "خانه اکسوریا", url: siteUrl }, schema]} />
    <div className="hero">
      <div className="hero-copy">
        <h1>{hero?.title || "خانه اکسوریا"}</h1>
        <p>{hero?.body || "مبلمان، محصولات چوبی و لوازم خانه"}</p>
        <Link className="button" href={heroHref}>{hero?.link_label || "دیدن محصولات"}</Link>
      </div>
      {hero?.image && <div className="hero-image"><StoreImage source={hero.image} alt={hero.title} sizes="(max-width: 650px) 95vw, 50vw" priority /></div>}
    </div>
    {features.map((section) => {
      const href = localPath(section.link);
      return <section key={section.id}>
        <SectionHeading href={href} label={section.link_label}>{section.title}</SectionHeading>
        {section.image && <div className="article-image"><StoreImage source={section.image} alt={section.title} sizes="95vw" /></div>}
        {section.body && <p className={section.kind === "testimonial" ? "panel" : "prose-fa"}>{section.body}</p>}
        {section.kind === "categories" && <CategoryCards categories={section.categories.length ? section.categories : categories ?? []} />}
        {["featured", "new", "best", "offers", "collection"].includes(section.kind) &&
          <CatalogCards products={section.products} />}
        {section.kind === "blog" && <ArticleCards articles={articles?.results.slice(0, 4) ?? []} />}
        {section.kind === "newsletter" && <Newsletter />}
      </section>;
    })}
    {!features.some((section) => section.kind === "categories") && <section>
      <SectionHeading href="/categories" label="همهٔ دسته‌بندی‌ها">دسته‌بندی‌ها</SectionHeading>
      <CategoryCards categories={categories ?? []} />
    </section>}
    {!features.some((section) => section.kind === "new") && <section>
      <SectionHeading href="/products" label="همهٔ محصولات">تازه‌های فروشگاه</SectionHeading>
      <CatalogCards products={products?.results.slice(0, 4) ?? []} />
    </section>}
  </div>;
}
