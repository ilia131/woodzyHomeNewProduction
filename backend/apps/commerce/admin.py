from django.contrib import admin
from django.core.exceptions import ValidationError

from .models import Coupon, Order, OrderLine
from .services import transition_order


class OrderLineInline(admin.TabularInline):
    model = OrderLine
    readonly_fields = ("variant", "product_snapshot", "variant_snapshot", "unit_price", "quantity")
    can_delete = False
    extra = 0

    def has_add_permission(self, request, obj=None):
        return False


def advance(modeladmin, request, queryset):
    next_status = {
        Order.Status.PAID: Order.Status.PROCESSING,
        Order.Status.PROCESSING: Order.Status.PACKAGING,
        Order.Status.PACKAGING: Order.Status.READY_TO_SHIP,
    }
    for order in queryset:
        if target := next_status.get(order.status):
            try:
                transition_order(order.pk, target, actor=request.user)
            except ValidationError as error:
                modeladmin.message_user(request, error.messages[0], level="error")


advance.short_description = "انتقال به مرحلهٔ بعدی آماده‌سازی"


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("number", "customer", "total", "status", "created_at")
    list_filter = ("status",)
    search_fields = ("number", "customer__phone")
    readonly_fields = tuple(field.name for field in Order._meta.fields)
    inlines = (OrderLineInline,)
    actions = (advance,)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Coupon)
class CouponAdmin(admin.ModelAdmin):
    list_display = ("code", "amount", "active", "expires_at")
    list_filter = ("active",)
    search_fields = ("code",)
