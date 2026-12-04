# Architecture

Nginx provides one public origin. Next.js renders Persian RTL storefront pages and calls Django over the internal network for server-side catalog and metadata. The browser uses same-origin /api/v1 requests. Django owns authorization, prices, reservations and order lifecycles. PostgreSQL is the source of truth. Django Admin manages commerce and published content. Persistent media is served separately from executable application code.

Separate account, catalog and commerce domains own their models and services. Payment adapters translate provider-specific requests and verified responses. A management command releases unpaid reservations subject to payment reconciliation. Phase 0 uses synchronous application processes and PostgreSQL.

## Trust boundaries

Drift between the browser's displayed price and the current database price is resolved during checkout. Guest carts use opaque identifiers. Logged-in requests use HTTP-only authentication cookies and a CSRF token for writes. HTTPS is required in production. Provider callbacks treat inbound fields as untrusted until matched against a recorded attempt and independently verified.

## Deployment boundaries

PostgreSQL and the internal Django and Next.js ports are private to the Compose network. Nginx serves the storefront, proxies the API and admin, and serves persisted media and collected admin assets. Operational tasks use Django management commands.

## Operations

The application uses inventory row locks, private customer querysets and immutable order snapshots. The database reservation command skips orders with unresolved gateway payments. Operators can rerun verification with the stored tracking ID. Private API responses use no-store caching and customer write operations enforce CSRF. Password changes revoke refresh tokens and changing the email requires the current password and separate email confirmation.

The application can be developed with a direct PostgreSQL connection, Django's development server and Next.js development rewrites. Production uses the configured same-origin Nginx ingress. No background processing infrastructure is needed.
