# Phase 0 checklist

- [x] 0.1 Architecture, Django, PostgreSQL, Next.js and Compose
- [x] 0.2 Authentication, catalog and inventory
- [x] 0.3 Cart, coupons, checkout and orders
- [x] 0.4 Zibal verification and idempotency
- [x] 0.5 Credit provider adapters and merchant validation
- [x] 0.6 Shipping quotes and tracking
- [x] 0.7 SEO, blog and homepage content
- [x] 0.8 Persian RTL storefront and dashboard
- [x] 0.9 Security review, application verification and deployment preparation

## Phase 0.1 verification

- Passed Django system checks, two API tests on PostgreSQL, and OpenAPI schema validation.
- Passed frontend lint, TypeScript checks and the Next.js production build.
- Passed Compose configuration validation and built the Django and Next.js images using the Cloud proxy CA as a build secret.
- Pending full-stack smoke test. The Cloud VM ran out of disk while Docker was creating the Compose containers, after both application images built. The storefront and API have yet to be verified together behind Nginx.

Application phases continue using direct checks against PostgreSQL. Docker, Nginx, and full-stack deployment checks are pending on the deployment server.

## Phase 0.2 verification

Seven PostgreSQL tests passed. Django system checks, OpenAPI validation with warnings treated as errors, and migration drift checks passed. SMTP delivery requires deployment verification when recovery email is configured.

## Phase 0.3 verification

Nine PostgreSQL tests and OpenAPI validation passed. Tests cover guest cart transfer, coupon recalculation, idempotent checkout, stock release and private address access.

## Phase 0.4 verification

Thirteen PostgreSQL tests, OpenAPI validation and migration drift checks passed. Zibal HTTP calls were mocked. Merchant activation, live verification and provider-side reconciliation are pending.

## Phase 0.5 verification

Fourteen PostgreSQL tests passed. The four unonboarded credit adapters reject unsupported operations and stay hidden from checkout even if an admin marks a provider record active. Real merchant integrations remain pending.

## Phase 0.6 verification

Fifteen PostgreSQL tests passed. OpenAPI and migration checks passed. Shipping prices are merchant-managed rules and manual quotations. Physical carrier acceptance and production rates require merchant configuration.

## Phase 0.7 verification

Eighteen PostgreSQL tests passed, covering publication visibility, sitemap indexing, redirects and newsletter signup. OpenAPI validation, migration drift checks, frontend lint, TypeScript and Next.js build passed.

## Phase 0.8 verification

Nineteen PostgreSQL tests, OpenAPI validation, migration checks, frontend lint, TypeScript and the Next.js production build passed. Public pages use server-rendered Django data. Private shopping and account screens use same-origin APIs.

## Phase 0.9 verification

- Passed 25 Django tests against PostgreSQL, including concurrent checkout of the last item, reservation release, email verification and mocked Zibal request and verification.
- Passed OpenAPI validation with warnings treated as errors, migration drift checks, static collection dry run, and Django production configuration checks with a test HTTPS origin and HSTS options enabled.
- Passed frontend lint, TypeScript and the Next.js production build. The production npm dependency audit reported zero vulnerabilities.
- Passed Chromium checkout with direct Next.js, Django and PostgreSQL. Coverage included server-rendered Persian product pages, metadata and structured data, guest-cart transfer, registration, address and shipping selection, order creation, tracking, sitemap, and desktop, tablet and mobile RTL layout.
- Passed Compose configuration validation and deployment script shell syntax validation. No final container builds or full Compose startup were attempted in Cloud.

## Deployment server and merchant verification

- [ ] Build the final images and verify Docker Compose startup, PostgreSQL health and persistence, Nginx routing, TLS, and public API/storefront access.
- [ ] Configure production inventory, shipping prices, homepage content and published policies.
- [ ] Configure and verify SMTP if enabling email recovery.
- [ ] Activate and verify Zibal with real merchant access in its applicable merchant environment. Confirm inquiry, cancellation and refund capabilities against the merchant contract before extending automated handling.
- [ ] Onboard Torob Pay, Digipay, Tara and SnappPay when their merchant contracts and credentials are available.
