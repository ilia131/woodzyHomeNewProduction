# Deployment

Configure environment values from .env.example. Use HTTPS at the public ingress and preserve the original scheme when proxying to Django. Persist PostgreSQL and media volumes. Run migrations before changing application traffic. Back up the database and media and verify restoration. Production release depends on passing the checks in DEVELOPMENT_ROADMAP.md.

## Local Compose

1. Copy .env.example to .env and set a random SECRET_KEY and POSTGRES_PASSWORD.
2. Set DATABASE_URL to a PostgreSQL URL using the configured database and user, with db:5432 as the host and port. URL-encode the password if it contains reserved characters.
3. Run docker compose up --build. Nginx listens on http://localhost:3000.
4. Confirm /api/v1/health/ and /api/v1/docs/ respond through Nginx.

For production set DEBUG=0 and configure FRONTEND_URL and ALLOWED_HOSTS. The Compose ingress binds only to loopback. Place a trusted TLS ingress in front, overwrite the X-Forwarded-Proto header at that ingress, and keep direct access to Nginx restricted.

## Deployment server verification

Set a random SECRET_KEY of at least 50 characters. Include the public hostname and the internal Compose service name backend in ALLOWED_HOSTS. Set FRONTEND_URL to the HTTPS origin and keep the loopback Nginx listener behind a trusted TLS proxy. Configure HSTS_INCLUDE_SUBDOMAINS and HSTS_PRELOAD only when appropriate for the complete domain. If reusing volumes created with the older root-run image, verify that the application user can write the media and collected static directories. If a database was migrated with the initial foundation's default Django user, follow DATABASE_DESIGN.md before moving any real data.

Run ./infra/deploy.sh on the deployment server. Verify image builds, PostgreSQL health and persistence, backend readiness, storefront API connectivity, Nginx routing, static and media serving, SSL behavior, and backup restoration. Both /api/v1/health/ and /api/v1/readiness/ should respond through the public ingress. Request Zibal merchant approval and verify a real payment and verification workflow in the appropriate merchant environment before opening checkout. Configure SMTP and verify email confirmation and password recovery if enabled.

Use Django Admin to add enabled shipping methods and pricing rules, record freight quotes and tracking, publish the required informational and policy pages, and configure the homepage sections. Run python manage.py release_expired_reservations from a controlled operational schedule or manually. The command skips unresolved gateway attempts. Check those with reconcile_zibal and the merchant panel before deciding on fulfillment.

## Direct application verification

Point DATABASE_URL at an accessible PostgreSQL database. From backend run python manage.py test, python manage.py makemigrations --check --dry-run and python manage.py spectacular --validate --fail-on-warn. From frontend run npm ci, npm run lint, npm run typecheck and npm run build.

For the isolated browser smoke test, create a disposable PostgreSQL database named khaneh_browser. Set DEBUG=1 and DATABASE_URL to that database, migrate, then run python backend/manage.py shell < tests/browser_fixture.py. Start Django on 127.0.0.1:8000 and Next.js with npm run dev -- --hostname 127.0.0.1. From frontend run npm run test:browser with Chromium installed. KHANEH_CHROMIUM overrides the browser binary and KHANEH_SMOKE_URL overrides the local frontend origin. Keep Zibal and other real payment providers disabled in this test environment.

## Storefront API and fonts

The production storefront uses https://api.woodzyhome.ir/api/v1 by default. Browser requests to /store-api/ are proxied by Next.js to the configured API, including registration, CSRF and session cookies. To use a local Compose backend, set INTERNAL_API_URL=http://backend:8000/api/v1. The API deployment must trust the actual storefront HTTPS origin in FRONTEND_URL. Keep the API host and storefront host distinct when deploying separate services.

Next.js downloads the variable Vazirmatn font from Google Fonts during the build and serves it locally. The build host needs HTTPS access to fonts.googleapis.com and fonts.gstatic.com. The Django admin serves its own checked-in WOFF2 subsets, including a preload for Arabic script.
