import { CatalogPage, type ListSearch } from "../../components/catalog-page";
import { pageMetadata } from "../../lib/seo";

export const dynamic = "force-dynamic";

export function generateMetadata() {
  return pageMetadata("/products", "همهٔ محصولات", "مبلمان، محصولات چوبی و لوازم خانه");
}

export default async function Products({ searchParams }: { searchParams: Promise<ListSearch> }) {
  return <CatalogPage title="همهٔ محصولات" path="/products" search={await searchParams} />;
}
