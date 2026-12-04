import type { Metadata } from "next";
import { CatalogPage, type ListSearch } from "../../components/catalog-page";

export const metadata: Metadata = { title: "جست‌وجو", robots: { index: false, follow: true } };

export default async function Search({ searchParams }: { searchParams: Promise<ListSearch> }) {
  const raw = await searchParams;
  const q = typeof raw.q === "string" ? raw.q.trim().slice(0, 100) : "";
  return <CatalogPage title={q ? `نتایج جست‌وجوی «${q}»` : "جست‌وجوی محصولات"} path="/search" search={{ ...raw, q }} />;
}
