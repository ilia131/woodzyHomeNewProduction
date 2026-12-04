# SEO architecture

Django owns editorial metadata, canonical overrides and indexing settings. Server-rendered Next.js routes use generateMetadata. Product offers derive from current SKU pricing and stock. Publish a sitemap from public records and use robots rules for private routes. Derive canonical links from the configured public origin.

## Editorial management

Django Admin indexes entries by the storefront path, including /, /products/{slug}, /categories/{slug}, /blog/{slug} and public policy routes. Editable metadata includes canonical URL, Open Graph, Twitter, indexing and structured data. Redirects accept internal destinations and validate chains. Sitemap entry eligibility follows publication state and indexing configuration.

Next.js uses server metadata helpers, public-origin canonical URLs, escaped JSON-LD and dynamic sitemap data. The layout sets the Persian document language and RTL direction. Draft and future-dated articles are excluded from public feeds. Articles support plain text and Markdown headings, lists and emphasis without raw HTML.

Production canonical and sitemap origins are set by FRONTEND_URL through PUBLIC_SITE_URL. Product and category metadata and structured data render with the page, including IRR offer amounts derived from authoritative toman prices. The storefront handles previously published internal paths using Django-managed redirect rules. Account, payment, order and other private routes carry noindex metadata.
