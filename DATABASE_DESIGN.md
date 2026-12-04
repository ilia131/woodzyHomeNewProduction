# Database design

Phone identifies a customer. Categories form a tree; products belong to categories, and each variant carries its own sellable SKU. Orders snapshot contact, destination, SKU and money in integer tomans. Inventory mutations acquire row locks in stable SKU order. Reservations, movements and checkout snapshots commit atomically. Payment attempts have unique internal references and provider-scoped transaction references. Verified payments and order transitions have an audit trail.

| Domain | Record ownership and constraints |
| --- | --- |
| Accounts | Normalized Iranian mobile number is unique. Addresses and wishlists belong to customers. |
| Catalog | A product owns display data, images and specifications. Every sellable configuration has a unique SKU, including the default configuration of a product with no visible options. |
| Inventory | A stock balance is associated with each sellable SKU. Reserved quantity cannot exceed on-hand quantity. Movements record the actor, cause and adjustment. |
| Shopping | Cart lines are unique by cart and SKU. Checkout owns coupon validation and stores immutable price and quantity snapshots on the order. |
| Payments | Payment and order records are retained for auditing. Provider events are sanitized and deduplicated. Order fulfillment can begin only after successful verification. |
| Content | Editorial publishing state determines which entries appear in public APIs and the sitemap. |

Phase 0.2 introduces the phone-based user model in its initial application migration. A database already migrated with the foundation's default Django user requires a separately planned user and foreign key migration. Fresh deployments should apply the current migration graph from an empty database.

Cart mutations serialize on the cart row. Checkout creates snapshots and updates inventory in ascending variant ID order. An invalid stock adjustment rolls back the entire checkout. Public order numbers and checkout idempotency keys are separate UUIDs.

Shipping uses ordered rules per method and a single shipment snapshot per order. Freight orders awaiting pricing hold stock and move to payment after an authenticated operator confirms the price. Shipment event rows preserve the delivery history. Zero-balance orders move directly to processing and have no gateway payment.

Published content, homepage sections, newsletter subscription records, SEO paths and redirects live in separate tables. Reviews and wishlist entries enforce a unique customer-product pair. Password recovery state is independent of phone-based authentication.
