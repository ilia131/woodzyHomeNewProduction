from django.conf import settings
from django.db import models


class ShippingMethod(models.Model):
    class Kind(models.TextChoices):
        POST = "post", "پست"
        TIPAX = "tipax", "تیپاکس"
        FREIGHT = "freight", "باربری"
        DEDICATED = "dedicated", "حمل اختصاصی"
        MANUAL = "manual", "ارسال هماهنگی‌شده"

    code = models.SlugField(unique=True, max_length=40)
    name = models.CharField(max_length=100)
    kind = models.CharField(max_length=14, choices=Kind)
    active = models.BooleanField(default=False)
    manual_quote = models.BooleanField(default=False)
    delivery_days = models.PositiveSmallIntegerField(default=3)

    def __str__(self):
        return self.name


class ShippingRule(models.Model):
    method = models.ForeignKey(ShippingMethod, on_delete=models.CASCADE, related_name="rules")
    province = models.CharField(max_length=80, blank=True)
    city = models.CharField(max_length=80, blank=True)
    max_weight_grams = models.PositiveIntegerField(null=True, blank=True)
    max_length_cm = models.PositiveIntegerField(null=True, blank=True)
    max_width_cm = models.PositiveIntegerField(null=True, blank=True)
    max_height_cm = models.PositiveIntegerField(null=True, blank=True)
    price = models.PositiveBigIntegerField()
    per_kg = models.PositiveIntegerField(default=0)
    priority = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("priority", "pk")


class Shipment(models.Model):
    class Status(models.TextChoices):
        QUOTE_REQUIRED = "quote_required", "در انتظار برآورد هزینه"
        READY = "ready", "در انتظار ارسال"
        SHIPPED = "shipped", "ارسال‌شده"
        DELIVERED = "delivered", "تحویل‌شده"

    order = models.OneToOneField("commerce.Order", on_delete=models.PROTECT, related_name="shipment")
    method = models.ForeignKey(ShippingMethod, on_delete=models.PROTECT)
    method_name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=Status)
    estimated_days = models.PositiveSmallIntegerField()
    tracking_number = models.CharField(max_length=100, blank=True)
    shipped_at = models.DateTimeField(null=True, blank=True)
    delivered_at = models.DateTimeField(null=True, blank=True)


class ShipmentEvent(models.Model):
    shipment = models.ForeignKey(Shipment, on_delete=models.PROTECT, related_name="events")
    status = models.CharField(max_length=20, choices=Shipment.Status)
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
