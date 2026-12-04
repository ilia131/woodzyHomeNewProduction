import { ArticleBody, PageHeading, StructuredData } from "./shop";
import { editorialSchema, pageMetadata, resolveMissing } from "../lib/seo";
import { readApi } from "../lib/store";
import type { ContentPage } from "../lib/types";

const page = (slug: string) => readApi<ContentPage>(`content/pages/${encodeURIComponent(slug)}/`);

export async function contentMetadata(slug: string, path: string, fallback: string) {
  const content = await page(slug);
  const result = await pageMetadata(path, content?.title || fallback);
  return content ? result : { ...result, robots: { index: false, follow: true } };
}

export async function ContentScreen({ slug, path, fallback }: { slug: string; path: string; fallback?: string }) {
  const content = await page(slug);
  if (!content && !fallback) return resolveMissing(path);
  return <article className="shell page-space">
    <StructuredData values={[await editorialSchema(path)]} /><PageHeading title={content?.title ?? fallback ?? ""} />
    {content ? <ArticleBody body={content.body} /> : <p className="empty">محتوای این صفحه هنوز منتشر نشده است.</p>}
  </article>;
}
