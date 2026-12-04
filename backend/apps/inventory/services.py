from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Movement, Stock


@transaction.atomic
def change_stock(variant_id, *, on_hand_delta=0, reserved_delta=0, reason, actor=None):
    stock, _ = Stock.objects.select_for_update().get_or_create(variant_id=variant_id)
    stock.on_hand += on_hand_delta
    stock.reserved += reserved_delta
    if not 0 <= stock.reserved <= stock.on_hand:
        raise ValidationError("موجودی کافی نیست.")
    stock.save(update_fields=["on_hand", "reserved"])
    Movement.objects.create(stock=stock, actor=actor, on_hand_delta=on_hand_delta,
                            reserved_delta=reserved_delta, reason=reason)
    return stock
