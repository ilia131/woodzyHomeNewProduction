from uuid import uuid4

from django.conf import settings
from django.db import models


class Address(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    recipient = models.CharField(max_length=150)
    phone = models.CharField(max_length=11)
    province = models.CharField(max_length=80)
    city = models.CharField(max_length=80)
    postal_code = models.CharField(max_length=10)
    line = models.CharField(max_length=400)


class Coupon(models.Model):
    code = models.CharField(max_length=32, unique=True)
    active = models.BooleanField(default=True)
    amount = models.PositiveBigIntegerField()
    minimum_subtotal = models.PositiveBigIntegerField(default=0)
    starts_at = models.DateTimeField(null=True, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)


class Cart(models.Model):
    token = models.UUIDField(default=uuid4, unique=True, editable=False)
    customer = models.OneToOneField(settings.AUTH_USER_MODEL, null=True, on_delete=models.CASCADE)
    coupon = models.ForeignKey(Coupon, null=True, blank=True, on_delete=models.SET_NULL)


class CartLine(models.Model):
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name="lines")
    variant = models.ForeignKey("catalog.Variant", on_delete=models.CASCADE)
    quantity = models.PositiveSmallIntegerField()

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("cart", "variant"), name="cart_variant_unique"),
            models.CheckConstraint(condition=models.Q(quantity__range=(1, 99)), name="cart_line_quantity"),
        ]


class Order(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "در انتظار بررسی"
        AWAITING_PAYMENT = "AWAITING_PAYMENT", "در انتظار پرداخت"
        PAID = "PAID", "پرداخت‌شده"
        PROCESSING = "PROCESSING", "در حال آماده‌سازی"
        PACKAGING = "PACKAGING", "در حال بسته‌بندی"
        READY_TO_SHIP = "READY_TO_SHIP", "آمادهٔ ارسال"
        SHIPPED = "SHIPPED", "ارسال‌شده"
        DELIVERED = "DELIVERED", "تحویل‌شده"
        CANCELLED = "CANCELLED", "لغوشده"
        REFUND_REQUESTED = "REFUND_REQUESTED", "درخواست بازپرداخت"
        PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "بازپرداخت جزئی"
        REFUNDED = "REFUNDED", "بازپرداخت‌شده"

    number = models.UUIDField(default=uuid4, unique=True, editable=False)
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    customer_contact = models.JSONField()
    shipping_address = models.JSONField()
    coupon_code = models.CharField(max_length=32, blank=True)
    subtotal = models.PositiveBigIntegerField()
    discount = models.PositiveBigIntegerField(default=0)
    shipping_cost = models.PositiveBigIntegerField(default=0)
    total = models.PositiveBigIntegerField()
    status = models.CharField(max_length=24, choices=Status, default=Status.AWAITING_PAYMENT)
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    checkout_key = models.UUIDField()

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [models.UniqueConstraint(fields=("customer", "checkout_key"), name="checkout_key_per_customer")]
        indexes = [models.Index(fields=("status", "expires_at"))]


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="lines")
    variant = models.ForeignKey("catalog.Variant", on_delete=models.PROTECT)
    product_snapshot = models.JSONField()
    variant_snapshot = models.JSONField()
    unit_price = models.PositiveBigIntegerField()
    quantity = models.PositiveSmallIntegerField()


class Reservation(models.Model):
    class State(models.TextChoices):
        HELD = "held"
        RELEASED = "released"
        DEDUCTED = "deducted"

    line = models.OneToOneField(OrderLine, on_delete=models.PROTECT)
    state = models.CharField(max_length=10, choices=State, default=State.HELD)


class OrderEvent(models.Model):
    order = models.ForeignKey(Order, on_delete=models.PROTECT, related_name="events")
    status = models.CharField(max_length=24, choices=Order.Status)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(auto_now_add=True)
