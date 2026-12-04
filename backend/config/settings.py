import os
from datetime import timedelta
from pathlib import Path

import dj_database_url
from django.core.exceptions import ImproperlyConfigured

BASE_DIR = Path(__file__).resolve().parent.parent
DEBUG = os.getenv("DEBUG") == "1"
SECRET_KEY = os.getenv("SECRET_KEY") or ("django-insecure-local-development" if DEBUG else "")
if not SECRET_KEY or (not DEBUG and (len(SECRET_KEY) < 50 or SECRET_KEY.startswith("django-insecure-"))):
    raise ImproperlyConfigured("Configure a high-entropy SECRET_KEY of at least 50 characters")
ALLOWED_HOSTS = os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
CSRF_TRUSTED_ORIGINS = [os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")]
if DEBUG:
    CSRF_TRUSTED_ORIGINS.extend(("http://localhost:3000", "http://127.0.0.1:3000"))
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SESSION_COOKIE_SECURE = CSRF_COOKIE_SECURE = not DEBUG
SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
SECURE_SSL_REDIRECT = not DEBUG
SECURE_REFERRER_POLICY = "no-referrer"
SECURE_HSTS_INCLUDE_SUBDOMAINS = os.getenv("HSTS_INCLUDE_SUBDOMAINS") == "1"
SECURE_HSTS_PRELOAD = os.getenv("HSTS_PRELOAD") == "1"

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
LANGUAGE_CODE = "fa"
TIME_ZONE = "UTC"
USE_TZ = True
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "assets"]
STATIC_ROOT = Path(os.getenv("STATIC_ROOT", BASE_DIR / "staticfiles"))
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(os.getenv("MEDIA_ROOT", BASE_DIR / "media"))
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

INSTALLED_APPS = [
    "django.contrib.admin", "django.contrib.auth", "django.contrib.contenttypes",
    "django.contrib.sessions", "django.contrib.messages", "django.contrib.staticfiles",
    "rest_framework", "drf_spectacular", "rest_framework_simplejwt.token_blacklist",
    "apps.accounts", "apps.catalog", "apps.inventory", "apps.commerce", "apps.payments", "apps.shipping", "apps.content",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "config.middleware.ApiCacheControl",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "DIRS": [BASE_DIR / "templates"],
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]
DATABASES = {"default": dj_database_url.config(conn_max_age=60)}
if not DATABASES["default"]:
    raise ImproperlyConfigured("DATABASE_URL must be configured")

AUTH_USER_MODEL = "accounts.User"
ACCESS_COOKIE = "khaneh_access"
REFRESH_COOKIE = "khaneh_refresh"
SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=int(os.getenv("JWT_ACCESS_LIFETIME", "5"))),
    "REFRESH_TOKEN_LIFETIME": timedelta(minutes=int(os.getenv("JWT_REFRESH_LIFETIME", "1440"))),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "CHECK_REVOKE_TOKEN": True,
}
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.CookieJWTAuthentication"],
    "DEFAULT_THROTTLE_CLASSES": ["rest_framework.throttling.ScopedRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"account": "30/min", "account_email": "4/hour", "payment_start": "10/min", "gateway_callback": "120/min"},
}
SPECTACULAR_SETTINGS = {"TITLE": "خانه", "VERSION": "1.0"}
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": f"django.contrib.auth.password_validation.{validator}"}
    for validator in (
        "UserAttributeSimilarityValidator", "MinimumLengthValidator",
        "CommonPasswordValidator", "NumericPasswordValidator",
    )
]

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
ACCOUNT_EMAIL_ENABLED = os.getenv("ACCOUNT_EMAIL_ENABLED") == "1"
EMAIL_HOST = os.getenv("EMAIL_HOST", "localhost")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "1") == "1"
EMAIL_TIMEOUT = 10
DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL", "webmaster@localhost")

ZIBAL_ENABLED = os.getenv("ZIBAL_ENABLED") == "1"
ZIBAL_MERCHANT_ID = os.getenv("ZIBAL_MERCHANT_ID", "")
ZIBAL_BASE_URL = os.getenv("ZIBAL_BASE_URL", "https://gateway.zibal.ir")
ZIBAL_CALLBACK_URL = os.getenv("ZIBAL_CALLBACK_URL", "")
ZIBAL_TIMEOUT = float(os.getenv("ZIBAL_TIMEOUT", "10"))

SPECTACULAR_SETTINGS["ENUM_NAME_OVERRIDES"] = {
    "OrderStatus": "apps.commerce.models.Order.Status",
    "PaymentStatus": "apps.payments.models.Payment.Status",
    "ShipmentStatus": "apps.shipping.models.Shipment.Status",
}
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"]["newsletter"] = "15/hour"
