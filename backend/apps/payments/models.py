from uuid import uuid4

from django.conf import settings
from django.db import models


class PaymentProvider(models.Model):
    code = models.SlugField(max_length=32, unique=True)
    name = models.CharField(max_length=100)
    kind = models.CharField(max_length=30)
    active = models.BooleanField(default=False)
    environment = models.CharField(max_length=16, default="production")
    public_configuration = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)


class Payment(models.Model):
    class Status(models.TextChoices):
        CREATED = "CREATED", "ایجادشده"
        INITIATED = "INITIATED", "ارسال‌شده"
        PENDING = "PENDING", "در انتظار بررسی"
        REQUIRES_ACTION = "REQUIRES_ACTION", "در انتظار پرداخت"
        SUCCEEDED = "SUCCEEDED", "پرداخت موفق"
        FAILED = "FAILED", "ناموفق"
        CANCELLED = "CANCELLED", "لغوشده"
        EXPIRED = "EXPIRED", "منقضی"
        REFUND_PENDING = "REFUND_PENDING", "در انتظار بازپرداخت"
        PARTIALLY_REFUNDED = "PARTIALLY_REFUNDED", "بازپرداخت جزئی"
        REFUNDED = "REFUNDED", "بازپرداخت‌شده"

    order = models.ForeignKey("commerce.Order", on_delete=models.PROTECT, related_name="payments")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    provider = models.ForeignKey(PaymentProvider, on_delete=models.PROTECT)
    amount = models.PositiveBigIntegerField()
    currency = models.CharField(max_length=3, default="IRT")
    status = models.CharField(max_length=24, choices=Status, default=Status.CREATED)
    reference = models.UUIDField(default=uuid4, unique=True, editable=False)
    provider_reference = models.CharField(max_length=64, null=True, blank=True)
    transaction_id = models.CharField(max_length=64, blank=True)
    checkout_url = models.URLField(blank=True)
    idempotency_key = models.UUIDField()
    error_code = models.CharField(max_length=32, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=("provider", "provider_reference"), name="payment_gateway_reference_unique"),
            models.UniqueConstraint(fields=("order", "idempotency_key"), name="payment_order_key_unique"),
            models.UniqueConstraint(fields=("order",), condition=models.Q(status__in=[
                "CREATED", "INITIATED", "PENDING", "REQUIRES_ACTION", "SUCCEEDED", "REFUND_PENDING",
                "PARTIALLY_REFUNDED", "REFUNDED",
            ]), name="payment_one_open_attempt"),
        ]


class PaymentEvent(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="events")
    event_type = models.CharField(max_length=40)
    provider_event_id = models.CharField(max_length=64, blank=True)
    metadata = models.JSONField(default=dict)
    processed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class PaymentRefund(models.Model):
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT, related_name="refunds")
    amount = models.PositiveBigIntegerField()
    status = models.CharField(max_length=24, choices=Payment.Status, default=Payment.Status.REFUND_PENDING)
    provider_refund_id = models.CharField(max_length=64, blank=True)
    reason = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
