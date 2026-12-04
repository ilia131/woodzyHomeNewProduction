import { CatalogCards, PageHeading, Pagination } from "./shop";
import { readApi } from "../lib/store";
import type { Page, ProductCard } from "../lib/types";

export type ListSearch = { page?: string; q?: string; featured?: string };

export async function CatalogPage({ title, description, path, search, category }: {
  title: string; description?: string; path: string; search: ListSearch; category?: string;
}) {
  const candidate = Number(search.page ?? "1");
  const page = Number.isSafeInteger(candidate) && candidate > 0 ? candidate : 1;
  const filters: Record<string, string> = {};
  if (search.q) filters.q = search.q.slice(0, 100);
  if (search.featured === "1") filters.featured = "1";
  const query = new URLSearchParams({ ...filters, page: String(page), view: "card" });
  if (category) query.set("category", category);
  const result = await readApi<Page<ProductCard>>(`catalog/products/?${query}`);
  return <div className="shell page-space">
    <PageHeading title={title} description={description} trail={category ? "دسته‌بندی‌ها" : undefined} />
    <CatalogCards products={result?.results ?? []} />
    <Pagination page={page} next={result?.next ?? null} previous={result?.previous ?? null} path={path} filters={filters} />
  </div>;
}
