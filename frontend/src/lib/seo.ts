import type { Metadata } from "next";
import { notFound, permanentRedirect, redirect } from "next/navigation";
import { localPath, mediaPath, readApi, siteUrl } from "./store";

type SEO = {
  meta_title: string;
  meta_description: string;
  canonical_url: string;
  og_title: string;
  og_description: string;
  og_image: string | null;
  twitter_title: string;
  twitter_description: string;
  robots_index: boolean;
  robots_follow: boolean;
  structured_data: Record<string, unknown>;
  schema_type: string;
};

export const seoFor = (path: string) => readApi<SEO>(`content/seo/?path=${encodeURIComponent(path)}`);

export async function pageMetadata(path: string, fallbackTitle: string, fallbackDescription = "", image?: string | null): Promise<Metadata> {
  const seo = await seoFor(path);
  const title = seo?.meta_title || fallbackTitle;
  const description = seo?.meta_description || fallbackDescription;
  const canonical = seo?.canonical_url || new URL(path, siteUrl).toString();
  const visual = mediaPath(seo?.og_image || image);
  return {
    title, description,
    metadataBase: new URL(siteUrl),
    alternates: { canonical },
    robots: { index: seo?.robots_index ?? true, follow: seo?.robots_follow ?? true },
    openGraph: { title: seo?.og_title || title, description: seo?.og_description || description,
      locale: "fa_IR", url: canonical, images: visual ? [visual] : [] },
    twitter: { card: visual ? "summary_large_image" : "summary",
      title: seo?.twitter_title || title, description: seo?.twitter_description || description,
      images: visual ? [visual] : [] },
  };
}

export async function resolveMissing(path: string): Promise<never> {
  const rule = await readApi<{ destination: string; permanent: boolean }>(
    `content/redirect/?path=${encodeURIComponent(path)}`,
  );
  const destination = localPath(rule?.destination);
  if (destination && rule?.permanent) permanentRedirect(destination);
  if (destination) redirect(destination);
  notFound();
}

export function jsonLd(value: object) {
  return JSON.stringify(value).replace(/</g, "\\u003c");
}

export async function editorialSchema(path: string) {
  const seo = await seoFor(path);
  if (!seo?.structured_data || !Object.keys(seo.structured_data).length) return null;
  return {
    "@context": "https://schema.org",
    ...(seo.schema_type ? { "@type": seo.schema_type } : {}),
    ...seo.structured_data,
  };
}

export function breadcrumbs(items: Array<{ name: string; path: string }>) {
  return {
    "@context": "https://schema.org",
    "@type": "BreadcrumbList",
    itemListElement: items.map(({ name, path }, index) => ({
      "@type": "ListItem", position: index + 1, name, item: new URL(path, siteUrl).toString(),
    })),
  };
}
