from dataclasses import dataclass
from datetime import timedelta

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import Shipment, ShipmentEvent, ShippingMethod


@dataclass(frozen=True)
class ShippingQuote:
    method: ShippingMethod
    amount: int | None


def shipping_quotes(address, lines):
    weight = sum(line.quantity * line.variant.weight_grams for line in lines)
    dimensions = ("length_cm", "width_cm", "height_cm")
    missing_weight = any(not line.variant.weight_grams for line in lines)
    for method in ShippingMethod.objects.filter(active=True).prefetch_related("rules").order_by("pk"):
        if method.manual_quote:
            yield ShippingQuote(method, None)
            continue
        for rule in method.rules.all():
            if rule.province and rule.province != address.province:
                continue
            if rule.city and rule.city != address.city:
                continue
            if rule.max_weight_grams is not None and (missing_weight or weight > rule.max_weight_grams):
                continue
            if any(
                getattr(rule, f"max_{field}") is not None
                and any(not getattr(line.variant, field) or getattr(line.variant, field) > getattr(rule, f"max_{field}")
                        for line in lines)
                for field in dimensions
            ):
                continue
            if rule.per_kg and missing_weight:
                continue
            yield ShippingQuote(method, rule.price + ((weight + 999) // 1000) * rule.per_kg)
            break


@transaction.atomic
def set_manual_quote(shipment_id, amount, actor):
    from apps.commerce.models import Order
    from apps.commerce.services import transition_order

    order_id = Shipment.objects.values_list("order_id", flat=True).get(pk=shipment_id)
    order = Order.objects.select_for_update().get(pk=order_id)
    shipment = Shipment.objects.select_for_update().get(pk=shipment_id)
    if shipment.status != Shipment.Status.QUOTE_REQUIRED or order.status != Order.Status.PENDING or amount < 0:
        raise ValidationError("ثبت هزینه برای این ارسال مجاز نیست.")
    order.shipping_cost = amount
    order.total = order.subtotal - order.discount + amount
    order.expires_at = timezone.now() + timedelta(minutes=30)
    order.save(update_fields=["shipping_cost", "total", "expires_at"])
    transition_order(order.pk, Order.Status.AWAITING_PAYMENT, actor=actor)
    if order.total == 0:
        transition_order(order.pk, Order.Status.PROCESSING, actor=actor)
    shipment.status = Shipment.Status.READY
    shipment.save(update_fields=["status"])
    ShipmentEvent.objects.create(shipment=shipment, status=shipment.status, actor=actor)


@transaction.atomic
def progress_shipment(shipment_id, target, actor, tracking=""):
    from apps.commerce.models import Order
    from apps.commerce.services import transition_order

    order_id = Shipment.objects.values_list("order_id", flat=True).get(pk=shipment_id)
    Order.objects.select_for_update().get(pk=order_id)
    shipment = Shipment.objects.select_for_update().get(pk=shipment_id)
    if target == Shipment.Status.SHIPPED and shipment.status == Shipment.Status.READY and tracking:
        transition_order(order_id, Order.Status.SHIPPED, actor=actor)
        shipment.tracking_number = tracking
        shipment.shipped_at = timezone.now()
    elif target == Shipment.Status.DELIVERED and shipment.status == Shipment.Status.SHIPPED:
        transition_order(order_id, Order.Status.DELIVERED, actor=actor)
        shipment.delivered_at = timezone.now()
    else:
        raise ValidationError("وضعیت ارسال یا شمارهٔ پیگیری معتبر نیست.")
    shipment.status = target
    shipment.save()
    ShipmentEvent.objects.create(shipment=shipment, status=target, actor=actor)
