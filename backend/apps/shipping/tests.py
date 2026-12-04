from uuid import uuid4

from django.test import TestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product, Variant
from apps.commerce.models import Address, Cart, CartLine, Order
from apps.commerce.services import transition_order
from apps.inventory.services import change_stock

from .models import Shipment, ShippingMethod, ShippingRule
from .services import progress_shipment, set_manual_quote


class ShippingTests(TestCase):
    def test_bulky_item_manual_quote_and_tracking(self):
        customer = User.objects.create_user("09123456789")
        address = Address.objects.create(customer=customer, recipient="نگار", phone=customer.phone,
                                         province="تهران", city="تهران", line="خیابان آزمایش", postal_code="1234567890")
        category = Category.objects.create(name="مبل", slug="مبل")
        product = Product.objects.create(name="مبل", sku="M", slug="مبل", category=category, active=True, base_price=1000)
        variant = Variant.objects.create(product=product, sku="M-V", weight_grams=55000, length_cm=180)
        change_stock(variant.pk, on_hand_delta=1, reason="آزمایش")
        CartLine.objects.create(cart=Cart.objects.create(customer=customer), variant=variant, quantity=1)
        post = ShippingMethod.objects.create(code="post", kind="post", name="پست", active=True)
        ShippingRule.objects.create(method=post, max_weight_grams=20000, price=50)
        freight = ShippingMethod.objects.create(code="freight", kind="freight", name="باربری", active=True, manual_quote=True)
        client = APIClient()
        client.force_authenticate(customer)
        self.assertEqual([r["code"] for r in client.post("/api/v1/shipping/quotes/", {"address": address.pk}).json()],
                         [freight.code])
        response = client.post("/api/v1/checkout/", {"shipping_method": freight.code, "address": address.pk,
                                                      "key": str(uuid4())})
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data["status"], Order.Status.PENDING)
        shipment = Shipment.objects.get()
        set_manual_quote(shipment.pk, 300, customer)
        shipment.order.refresh_from_db()
        self.assertEqual(shipment.order.total, 1300)
        for status in (Order.Status.PAID, Order.Status.PROCESSING, Order.Status.PACKAGING, Order.Status.READY_TO_SHIP):
            transition_order(shipment.order_id, status, payment_verified=status == Order.Status.PAID)
        progress_shipment(shipment.pk, Shipment.Status.SHIPPED, customer, "TRACK-001")
        progress_shipment(shipment.pk, Shipment.Status.DELIVERED, customer)
        result = client.get(f"/api/v1/orders/{shipment.order.number}/").json()
        self.assertEqual(result["status"], Order.Status.DELIVERED)
        self.assertEqual(result["shipment"]["tracking_number"], "TRACK-001")
        self.assertEqual(len(result["shipment"]["events"]), 4)
