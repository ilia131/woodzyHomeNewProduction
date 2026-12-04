# API specification

The /api/v1 namespace exposes health, authentication, catalog, checkout, orders, payment methods and content as each phase lands. Public reads expose published records. Customer reads scope records to their owner. Stateful browser requests use CSRF and same-origin cookies. Payment callbacks use server-to-server verification. OpenAPI describes implemented endpoints.

## Implemented foundation endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| GET | /api/v1/health/ | API process health |
| GET | /api/v1/schema/ | OpenAPI schema |
| GET | /api/v1/docs/ | Swagger UI |
| GET | /api/v1/redoc/ | ReDoc |

## Accounts and catalog

- GET /api/v1/auth/csrf/ returns a token for the X-CSRFToken header on state-changing browser requests.
- POST /api/v1/auth/{register,login,refresh,logout}/ manages HTTP-only access and refresh cookies. Refresh rotates and blacklists the previous token.
- GET or PATCH /api/v1/auth/profile/ accesses the signed-in customer.
- POST /api/v1/auth/password/{reset,confirm}/ handles optional email password recovery.
- GET /api/v1/catalog/categories/ and /api/v1/catalog/categories/{slug}/ expose published categories.
- GET /api/v1/catalog/products/ supports q, category and featured query parameters. GET /api/v1/catalog/products/{slug}/ partners product metadata with sellable variants and stock availability.

## Shopping and orders

- GET/POST /api/v1/addresses/ and GET/PATCH/DELETE /api/v1/addresses/{id}/ manage customer-owned addresses.
- GET/PUT /api/v1/cart/ displays the cart or sets the quantity for a variant. Zero removes a line. The guest cart uses an opaque HTTP-only cookie and is merged into the signed-in cart.
- PUT /api/v1/cart/coupon/ accepts a code. An empty code removes it.
- POST /api/v1/checkout/ accepts an address ID and an idempotency UUID. Repeating the UUID returns the original order.
- GET /api/v1/orders/ and /api/v1/orders/{number}/ expose private history. POST /api/v1/orders/{number}/cancel/ releases an unpaid order.

## Payments

- GET /api/v1/payments/methods/ lists configured and enabled payment providers.
- POST /api/v1/payments/start/ takes an owned order UUID, provider code and idempotency UUID.
- GET /api/v1/payments/{reference}/ shows a customer's payment status and confirmed verification time.
- GET /api/v1/payments/zibal/callback/ looks up the provider tracking ID and redirects to the Persian result route after attempting server-side verification.

## Shipping

- POST /api/v1/shipping/quotes/ takes a customer address ID and prices eligible methods against the current cart.
- POST /api/v1/checkout/ requires the selected shipping_method code. Checkout recalculates its fee. A null quote amount creates an order awaiting a freight quote.
- Private order responses include the shipment method, ETA, milestones and tracking number.

## Content and SEO

GET /api/v1/content/{homepage,articles,sitemap}/ supplies public sections, articles and sitemap entries. Article and published static page details are available at /articles/{slug}/ and /pages/{slug}/ under that prefix. SEO and redirect lookups accept a path query parameter. POST /api/v1/content/newsletter/ records a subscription when a published newsletter section exists.

## Storefront account features and readiness

- POST /api/v1/cart/ increments quantity and PUT sets quantity.
- POST /api/v1/auth/password/change/ requires the current password and invalidates existing refresh tokens.
- Changing the recovery email through the profile requires the current password. POST /api/v1/auth/email/verify/ sends a confirmation link and /api/v1/auth/email/confirm/ consumes its signed token. Password recovery requires a confirmed address.
- GET /api/v1/payments/history/ returns only payments owned by the current customer.
- GET /api/v1/catalog/wishlist/ and PUT/DELETE /api/v1/catalog/wishlist/{slug}/ manage saved products.
- GET /api/v1/catalog/products/{slug}/reviews/ returns approved reviews. POST /api/v1/catalog/products/{slug}/reviews/submit/ accepts reviews from customers with a delivered order containing the product.
- GET /api/v1/readiness/ checks the database and returns 503 on database failure.
