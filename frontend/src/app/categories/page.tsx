import { CategoryCards, PageHeading } from "../../components/shop";
import { pageMetadata } from "../../lib/seo";
import { readApi } from "../../lib/store";
import type { Category } from "../../lib/types";

export const dynamic = "force-dynamic";

export function generateMetadata() {
  return pageMetadata("/categories", "دسته‌بندی‌ها");
}

export default async function Categories() {
  const categories = await readApi<Category[]>("catalog/categories/") ?? [];
  return <div className="shell page-space"><PageHeading title="دسته‌بندی‌ها" /><CategoryCards categories={categories} /></div>;
}
