import { ArticleBody, ArticleCards, PageHeading, SectionHeading, StoreImage, StructuredData } from "../../../components/shop";
import { jalali } from "../../../lib/format";
import { breadcrumbs, editorialSchema, pageMetadata, resolveMissing } from "../../../lib/seo";
import { mediaPath, readApi, routeSegment, siteUrl } from "../../../lib/store";
import type { Article } from "../../../lib/types";

type Props = { params: Promise<{ slug: string }> };

async function load(slug: string) {
  return await readApi<Article>(`content/articles/${encodeURIComponent(slug)}/`) ?? await resolveMissing(`/blog/${slug}`);
}

export async function generateMetadata({ params }: Props) {
  const slug = routeSegment((await params).slug);
  const article = await load(slug);
  return pageMetadata(`/blog/${slug}`, article.title, article.summary, article.image);
}

export default async function ArticlePage({ params }: Props) {
  const slug = routeSegment((await params).slug);
  const article = await load(slug);
  const path = `/blog/${slug}`;
  const image = mediaPath(article.image);
  return <article className="shell page-space stack">
    <StructuredData values={[{
      "@context": "https://schema.org", "@type": "Article", headline: article.title, author: { "@type": "Person", name: article.author },
      datePublished: article.published_at, dateModified: article.updated_at, mainEntityOfPage: new URL(path, siteUrl).toString(),
      ...(image ? { image: new URL(image, siteUrl).toString() } : {}),
    }, breadcrumbs([{ name: "خانه", path: "/" }, { name: "مجله", path: "/blog" }, { name: article.title, path }]),
      await editorialSchema(path)]} />
    <PageHeading title={article.title} description={article.summary} trail="مجلهٔ خانه" />
    <p className="quiet">{article.topic} · {article.author} · {jalali(article.published_at)}</p>
    {article.image && <div className="article-image"><StoreImage source={article.image} alt={article.title} sizes="95vw" priority /></div>}
    <ArticleBody body={article.body ?? ""} />
    {Boolean(article.related?.length) && <section><SectionHeading>مطالب مرتبط</SectionHeading>
      <ArticleCards articles={article.related ?? []} /></section>}
  </article>;
}
