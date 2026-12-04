import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  htmlLimitedBots: /.*/,
  skipTrailingSlashRedirect: true,
  async rewrites() {
    if (process.env.NODE_ENV !== "development") return [];
    const api = process.env.INTERNAL_API_URL ?? "http://127.0.0.1:8000/api/v1";
    return [
      { source: "/api/v1/:path*", destination: `${api}/:path*/` },
      { source: "/media/:path*", destination: `${new URL(api).origin}/media/:path*` },
    ];
  },
};

export default config;
