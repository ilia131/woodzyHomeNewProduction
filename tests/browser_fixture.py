"""Create fixtures only in the dedicated disposable browser-test database."""

from django.conf import settings
from django.db import connection, transaction

from apps.catalog.models import Category, Product, Variant
from apps.content.models import SEO
from apps.inventory.models import Stock
from apps.inventory.services import change_stock
from apps.shipping.models import ShippingMethod, ShippingRule


if not settings.DEBUG or connection.settings_dict["NAME"] != "khaneh_browser":
    raise RuntimeError("Use DEBUG=1 and a dedicated PostgreSQL database named khaneh_browser.")

with transaction.atomic():
    category, _ = Category.objects.get_or_create(slug="میز", defaults={"name": "میز"})
    product, _ = Product.objects.get_or_create(slug="میز-گردو", defaults={
        "name": "میز گردو", "sku": "SMOKE-1", "category": category, "active": True,
        "base_price": 2_500_000, "short_description": "محصول آزمایشی برای بررسی مسیر خرید",
    })
    variant, _ = Variant.objects.get_or_create(sku="SMOKE-V1", defaults={
        "product": product, "material": "گردو", "weight_grams": 8000,
    })
    stock, _ = Stock.objects.get_or_create(variant=variant)
    if stock.available < 8:
        change_stock(variant.pk, on_hand_delta=8 - stock.available, reason="آزمایش مرورگر")
    method, _ = ShippingMethod.objects.get_or_create(code="post", defaults={
        "name": "پست", "kind": "post", "active": True,
    })
    ShippingRule.objects.get_or_create(method=method, price=75_000, max_weight_grams=50_000)
    SEO.objects.get_or_create(path="/products/میز-گردو", defaults={"meta_title": "میز گردو از کارگاه خانه"})
