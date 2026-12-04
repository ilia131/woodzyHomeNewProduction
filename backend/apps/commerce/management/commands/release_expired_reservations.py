from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.commerce.models import Order
from apps.commerce.services import transition_order


class Command(BaseCommand):
    help = "آزادسازی موجودی سفارش‌های پرداخت‌نشده پس از انقضا"

    def handle(self, *args, **options):
        expired = Order.objects.filter(status__in=(Order.Status.AWAITING_PAYMENT, Order.Status.PENDING), expires_at__lte=timezone.now())
        released = 0
        for order_id in expired.values_list("pk", flat=True).iterator():
            try:
                transition_order(order_id, Order.Status.CANCELLED)
            except ValidationError:
                continue
            released += 1
        self.stdout.write(str(released))
