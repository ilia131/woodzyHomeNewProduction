import type { MetadataRoute } from "next";
import { localPath, readApi, siteUrl } from "../lib/store";

export const dynamic = "force-dynamic";

export default async function sitemap(): Promise<MetadataRoute.Sitemap> {
  const entries = await readApi<Array<{ path: string; modified: string | null }>>("content/sitemap/") ?? [];
  return entries.flatMap(({ path, modified }) => localPath(path)
    ? [{ url: new URL(path, siteUrl).toString(), lastModified: modified ?? undefined }]
    : []);
}
