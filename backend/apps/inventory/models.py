from django.conf import settings
from django.db import models


class Stock(models.Model):
    variant = models.OneToOneField("catalog.Variant", on_delete=models.PROTECT, related_name="stock")
    on_hand = models.PositiveIntegerField(default=0)
    reserved = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=3)

    class Meta:
        constraints = [models.CheckConstraint(
            condition=models.Q(on_hand__gte=models.F("reserved")), name="stock_covers_reservations",
        )]

    @property
    def available(self):
        return self.on_hand - self.reserved

    @property
    def low_stock(self):
        return self.available <= self.low_stock_threshold


class Movement(models.Model):
    stock = models.ForeignKey(Stock, on_delete=models.PROTECT, related_name="movements")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL)
    on_hand_delta = models.IntegerField(default=0)
    reserved_delta = models.IntegerField(default=0)
    reason = models.CharField(max_length=200)
    created_at = models.DateTimeField(auto_now_add=True)
