import { CatalogPage, type ListSearch } from "../../../components/catalog-page";
import { StructuredData } from "../../../components/shop";
import { breadcrumbs, editorialSchema, pageMetadata, resolveMissing } from "../../../lib/seo";
import { readApi, routeSegment } from "../../../lib/store";
import type { Category } from "../../../lib/types";

type Props = { params: Promise<{ slug: string }>; searchParams: Promise<ListSearch> };

async function load(slug: string) {
  return await readApi<Category>(`catalog/categories/${encodeURIComponent(slug)}/`) ?? await resolveMissing(`/categories/${slug}`);
}

export async function generateMetadata({ params }: Props) {
  const slug = routeSegment((await params).slug);
  const category = await load(slug);
  return pageMetadata(`/categories/${slug}`, category.name, category.description, category.image);
}

export default async function CategoryPage({ params, searchParams }: Props) {
  const slug = routeSegment((await params).slug);
  const category = await load(slug);
  const path = `/categories/${slug}`;
  return <>
    <StructuredData values={[breadcrumbs([{ name: "خانه", path: "/" }, { name: "دسته‌بندی‌ها", path: "/categories" },
      { name: category.name, path }]), await editorialSchema(path)]} />
    <CatalogPage title={category.name} description={category.description} search={await searchParams} path={path} category={slug} />
  </>;
}
