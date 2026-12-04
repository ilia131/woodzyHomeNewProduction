from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.db.models import F
from django import forms

from .models import Movement, Stock
from .services import change_stock


class StockForm(forms.ModelForm):
    adjustment = forms.IntegerField(label="تغییر موجودی", required=False)
    reason = forms.CharField(label="دلیل تغییر", max_length=200, required=False)

    class Meta:
        model = Stock
        fields = ("variant", "low_stock_threshold")

    def clean(self):
        data = super().clean()
        if data.get("adjustment") and not data.get("reason"):
            self.add_error("reason", "دلیل تغییر الزامی است.")
        return data


class LowStockFilter(admin.SimpleListFilter):
    title = "موجودی"
    parameter_name = "availability"

    def lookups(self, request, model_admin):
        return (("low", "کم‌موجودی"),)

    def queryset(self, request, queryset):
        if self.value() == "low":
            return queryset.filter(on_hand__lte=F("reserved") + F("low_stock_threshold"))
        return queryset


@admin.register(Stock)
class StockAdmin(admin.ModelAdmin):
    form = StockForm
    list_display = ("variant", "on_hand", "reserved", "available", "low_stock")
    list_filter = (LowStockFilter,)
    search_fields = ("variant__sku", "variant__product__name")

    def get_readonly_fields(self, request, obj=None):
        return ("variant", "on_hand", "reserved") if obj else ()

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if change:
            obj.save(update_fields=["low_stock_threshold"])
        else:
            super().save_model(request, obj, form, change)
        if adjustment := form.cleaned_data.get("adjustment"):
            try:
                change_stock(obj.variant_id, on_hand_delta=adjustment,
                             reason=form.cleaned_data["reason"], actor=request.user)
            except ValidationError as error:
                self.message_user(request, error.messages[0], level=messages.ERROR)


@admin.register(Movement)
class MovementAdmin(admin.ModelAdmin):
    list_display = ("stock", "on_hand_delta", "reserved_delta", "reason", "created_at")
    readonly_fields = ("stock", "actor", "on_hand_delta", "reserved_delta", "reason", "created_at")

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
