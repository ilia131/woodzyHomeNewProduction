import type { MetadataRoute } from "next";
import { siteUrl } from "../lib/store";

export const dynamic = "force-dynamic";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", allow: "/", disallow: [
      "/api/", "/admin/", "/account/", "/orders/", "/cart", "/checkout", "/payment/", "/wishlist", "/search",
    ] },
    sitemap: `${siteUrl}/sitemap.xml`,
  };
}
