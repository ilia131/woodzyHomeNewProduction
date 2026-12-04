from datetime import timedelta
from unittest.mock import patch
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User
from apps.catalog.models import Category, Product, Variant
from apps.commerce.models import Order, OrderEvent, OrderLine, Reservation
from apps.inventory.services import change_stock
from apps.commerce.services import transition_order

from .models import Payment, PaymentProvider
from .providers.base import GatewayUnavailable


@override_settings(ZIBAL_ENABLED=True, ZIBAL_MERCHANT_ID="test-unit", ZIBAL_BASE_URL="https://gateway.zibal.ir",
                   ZIBAL_CALLBACK_URL="https://shop.example.test/api/v1/payments/zibal/callback/")
class ZibalTests(TestCase):
    def setUp(self):
        self.customer = User.objects.create_user("09123456789")
        self.order = Order.objects.create(customer=self.customer, customer_contact={}, shipping_address={},
                                          total=1200, subtotal=1200, expires_at=timezone.now() + timedelta(minutes=5),
                                          checkout_key=uuid4())
        category = Category.objects.create(name="آزمایش", slug="آزمایش")
        product = Product.objects.create(name="آزمایش", slug="محصول-آزمایش", sku="TEST",
                                         category=category, base_price=1200, active=True)
        variant = Variant.objects.create(product=product, sku="TEST-1")
        change_stock(variant.pk, on_hand_delta=1, reserved_delta=1, reason="آزمایش")
        line = OrderLine.objects.create(order=self.order, variant=variant, product_snapshot={}, variant_snapshot={},
                                        unit_price=1200, quantity=1)
        Reservation.objects.create(line=line)
        self.provider = PaymentProvider.objects.create(code="zibal", name="زیبال", kind="online", active=True)
        self.client = APIClient()
        self.client.force_authenticate(self.customer)
        self.payload = {"order": str(self.order.number), "provider": "zibal", "key": str(uuid4())}

    @patch("apps.payments.providers.zibal.Zibal.post")
    def test_request_and_duplicate_verified_callback(self, request):
        request.side_effect = [
            {"result": 100, "trackId": 42},
            {"result": 100, "status": 1, "amount": 12000, "refNumber": "123456"},
        ]
        response = self.client.post("/api/v1/payments/start/", self.payload)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(response.data["checkout_url"], "https://gateway.zibal.ir/start/42")
        self.assertEqual(self.client.post("/api/v1/payments/start/", self.payload).data, response.data)
        self.assertEqual(request.call_args.args[1]["amount"], 12000)
        for _ in range(2):
            self.assertEqual(self.client.get("/api/v1/payments/zibal/callback/?trackId=42&success=0").status_code, 302)
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.PAID)
        self.assertEqual(Payment.objects.get().transaction_id, "123456")
        self.assertEqual(Reservation.objects.get().state, Reservation.State.DEDUCTED)
        self.assertEqual(OrderEvent.objects.filter(status=Order.Status.PAID).count(), 1)
        self.assertEqual(request.call_count, 2)

    @patch("apps.payments.providers.zibal.Zibal.post")
    def test_mismatch_and_timeout_never_fulfil(self, request):
        request.side_effect = [{"result": 100, "trackId": 1},
                               {"result": 100, "status": 1, "amount": 1}, GatewayUnavailable()]
        self.client.post("/api/v1/payments/start/", self.payload)
        for _ in range(2):
            self.client.get("/api/v1/payments/zibal/callback/?trackId=1&success=1")
        self.order.refresh_from_db()
        self.assertEqual(self.order.status, Order.Status.AWAITING_PAYMENT)
        self.assertEqual(Payment.objects.get().status, Payment.Status.PENDING)
        with self.assertRaises(ValidationError):
            transition_order(self.order.pk, Order.Status.CANCELLED)

    @override_settings(ZIBAL_MERCHANT_ID="")
    def test_missing_configuration_hides_provider(self):
        self.assertEqual(self.client.get("/api/v1/payments/methods/").data, [])
        self.assertEqual(self.client.post("/api/v1/payments/start/", self.payload).status_code, 400)

    @patch("apps.payments.providers.zibal.Zibal.post", return_value={"result": 104})
    def test_rejected_creation(self, request):
        response = self.client.post("/api/v1/payments/start/", self.payload)
        self.assertEqual(response.data["status"], Payment.Status.FAILED)
        self.assertFalse(response.data["checkout_url"])


class CreditProviderTests(TestCase):
    def test_unonboarded_adapters_are_hidden_and_explicitly_unsupported(self):
        from .providers.base import UnsupportedOperation
        from .providers.registry import ADAPTERS

        for code in ("torob-pay", "digipay", "tara", "snapp-pay"):
            with self.subTest(code=code):
                PaymentProvider.objects.create(code=code, name=code, kind="credit", active=True)
                self.assertFalse(ADAPTERS[code].configured())
                with self.assertRaises(UnsupportedOperation):
                    ADAPTERS[code].create_payment(None)
        self.assertEqual(self.client.get("/api/v1/payments/methods/").json(), [])
