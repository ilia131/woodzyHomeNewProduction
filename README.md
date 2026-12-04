# KhanehAksoria | خانه اکسوریا

A Persian RTL store for furniture, wooden goods and home accessories. The storefront is Next.js. Django REST Framework and PostgreSQL provide the catalog, account, inventory, checkout, payment, shipping and editorial APIs, with Django Admin for management.

## Documentation

- [Architecture](ARCHITECTURE.md)
- [Database design](DATABASE_DESIGN.md)
- [API specification](API_SPECIFICATION.md)
- [Payment integrations](PAYMENT_INTEGRATIONS.md)
- [SEO architecture](SEO_ARCHITECTURE.md)
- [Development roadmap and verification](DEVELOPMENT_ROADMAP.md)
- [Deployment and local checks](DEPLOYMENT.md)

Configure actual inventory, shipping rules, content and payment provider records through Django Admin. The repository contains no production catalog or operator credentials. Automated checkout uses isolated fixtures and mocked payment calls.
