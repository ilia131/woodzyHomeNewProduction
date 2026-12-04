import { ArticleCards, PageHeading, Pagination } from "../../components/shop";
import { pageMetadata } from "../../lib/seo";
import { readApi } from "../../lib/store";
import type { Article, Page } from "../../lib/types";

export const dynamic = "force-dynamic";

export function generateMetadata() {
  return pageMetadata("/blog", "مجلهٔ خانه");
}

export default async function Blog({ searchParams }: { searchParams: Promise<{ page?: string }> }) {
  const candidate = Number((await searchParams).page ?? 1);
  const page = Number.isSafeInteger(candidate) && candidate > 0 ? candidate : 1;
  const articles = await readApi<Page<Article>>(`content/articles/?page=${page}`);
  return <div className="shell page-space"><PageHeading title="مجلهٔ خانه" /><ArticleCards articles={articles?.results ?? []} />
    <Pagination page={page} next={articles?.next ?? null} previous={articles?.previous ?? null} path="/blog" />
  </div>;
}
