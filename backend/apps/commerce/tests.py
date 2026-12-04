from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import close_old_connections, connection, connections
from django.test import TestCase, TransactionTestCase
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product, Variant
from apps.inventory.services import change_stock
from apps.shipping.models import ShippingMethod, ShippingRule

from .models import Cart, Coupon, Order, Reservation
from .services import transition_order


class CommerceTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.customer = User.objects.create_user("09123456789", "secret", name="نگار")
        self.category = Category.objects.create(name="میز", slug="میز")
        product = Product.objects.create(name="میز", slug="میز-گردو", sku="P1",
                                         category=self.category, base_price=1000, active=True)
        self.variant = Variant.objects.create(product=product, sku="P1-V")
        change_stock(self.variant.pk, on_hand_delta=3, reason="آزمایش")
        method = ShippingMethod.objects.create(code="post", name="پست", kind="post", active=True)
        ShippingRule.objects.create(method=method, price=50)
        self.csrf = {"HTTP_X_CSRFTOKEN": self.client.get("/api/v1/auth/csrf/").json()["token"]}

    def test_guest_cart_checkout_coupon_idempotency_and_release(self):
        response = self.client.put("/api/v1/cart/", {"variant": self.variant.pk, "quantity": 2}, **self.csrf)
        self.assertEqual(response.status_code, 200, response.data)
        self.client.force_authenticate(self.customer)
        address = self.client.post("/api/v1/addresses/", {
            "recipient": "نگار", "phone": self.customer.phone, "province": "تهران", "city": "تهران",
            "postal_code": "۱۲۳۴۵۶۷۸۹۰", "line": "خیابان آزمایش",
        })
        self.assertEqual(address.status_code, 201, address.data)
        Coupon.objects.create(code="TEST", amount=200)
        self.assertEqual(self.client.put("/api/v1/cart/coupon/", {"code": "TEST"}, **self.csrf).status_code, 200)
        checkout = {"address": address.json()["id"], "key": str(uuid4()), "shipping_method": "post"}
        order = self.client.post("/api/v1/checkout/", checkout)
        self.assertEqual(order.status_code, 201, order.data)
        self.assertEqual(order.json()["total"], 1850)
        self.assertEqual(self.client.post("/api/v1/checkout/", checkout).status_code, 200)
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(self.variant.stock.reserved, 2)
        with self.assertRaises(ValidationError):
            transition_order(Order.objects.get().pk, Order.Status.PAID)
        number = order.json()["number"]
        self.assertEqual(self.client.post(f"/api/v1/orders/{number}/cancel/").status_code, 200)
        self.variant.stock.refresh_from_db()
        self.assertEqual(self.variant.stock.reserved, 0)
        self.assertEqual(Reservation.objects.get().state, Reservation.State.RELEASED)
        self.assertFalse(Cart.objects.get(customer=self.customer).lines.exists())

    def test_full_discount_proceeds_without_a_gateway_payment(self):
        from .models import Address, CartLine
        from .services import checkout

        customer = self.customer
        address = Address.objects.create(customer=customer, recipient="نگار", phone=customer.phone,
                                         province="تهران", city="تهران", postal_code="1234567890", line="نشانی")
        coupon = Coupon.objects.create(code="FULL", amount=1000)
        cart = Cart.objects.create(customer=customer, coupon=coupon)
        CartLine.objects.create(cart=cart, variant=self.variant, quantity=1)
        ShippingRule.objects.update(price=0)
        order, _ = checkout(customer=customer, address_id=address.pk, key=uuid4(), shipping_method="post")
        self.assertEqual(order.status, Order.Status.PROCESSING)
        self.assertFalse(order.payments.exists())
        self.assertEqual(Reservation.objects.get().state, Reservation.State.DEDUCTED)

    def test_private_addresses(self):
        self.assertEqual(self.client.get("/api/v1/addresses/").status_code, 401)


class CheckoutConcurrencyTests(TransactionTestCase):
    def test_competing_checkouts_cannot_oversell(self):
        if connection.vendor != "postgresql":
            self.skipTest("این آزمون به قفل سطری PostgreSQL نیاز دارد.")
        from concurrent.futures import ThreadPoolExecutor
        from threading import Barrier

        from apps.inventory.models import Stock
        from .models import Address, CartLine
        from .services import checkout

        category = Category.objects.create(name="میز", slug="میز")
        product = Product.objects.create(name="میز", slug="میز", sku="P",
                                         category=category, base_price=300, active=True)
        variant = Variant.objects.create(product=product, sku="V", weight_grams=2000)
        change_stock(variant.pk, on_hand_delta=1, reason="آزمایش")
        method = ShippingMethod.objects.create(code="post", name="پست", kind="post", active=True)
        ShippingRule.objects.create(method=method, price=50)
        addresses = []
        for n in range(2):
            customer = User.objects.create_user(f"0912345678{n}")
            address = Address.objects.create(customer=customer, recipient="خریدار", phone=customer.phone,
                                             city="تهران", province="تهران", postal_code="1234567890", line="نشانی")
            CartLine.objects.create(cart=Cart.objects.create(customer=customer), variant=variant, quantity=1)
            addresses.append(address)
        ready = Barrier(2)

        def place(address):
            close_old_connections()
            try:
                ready.wait(timeout=5)
                checkout(customer=address.customer, address_id=address.pk, key=uuid4(), shipping_method="post")
            except ValidationError:
                return False
            finally:
                connections.close_all()
            return True

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertCountEqual(pool.map(place, addresses), [True, False])
        self.assertEqual(Order.objects.count(), 1)
        self.assertEqual(Stock.objects.get(variant=variant).reserved, 1)
