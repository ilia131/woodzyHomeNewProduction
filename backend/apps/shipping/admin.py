from django import forms
from django.contrib import admin, messages
from django.core.exceptions import ValidationError

from .models import Shipment, ShipmentEvent, ShippingMethod, ShippingRule
from .services import progress_shipment, set_manual_quote


class ShippingRuleInline(admin.TabularInline):
    model = ShippingRule
    extra = 0


@admin.register(ShippingMethod)
class ShippingMethodAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "active", "manual_quote", "delivery_days")
    list_filter = ("kind", "active", "manual_quote")
    inlines = (ShippingRuleInline,)


class ShipmentForm(forms.ModelForm):
    quote_amount = forms.IntegerField(label="هزینهٔ دستی (تومان)", min_value=0, required=False)
    tracking = forms.CharField(label="شمارهٔ پیگیری جدید", max_length=100, required=False)
    delivered = forms.BooleanField(label="تأیید تحویل", required=False)

    class Meta:
        model = Shipment
        fields = ()


@admin.register(Shipment)
class ShipmentAdmin(admin.ModelAdmin):
    form = ShipmentForm
    list_display = ("order", "method_name", "status", "tracking_number")
    list_filter = ("status", "method")
    search_fields = ("tracking_number", "order__number")
    readonly_fields = tuple(field.name for field in Shipment._meta.fields)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        values = form.cleaned_data
        try:
            if values.get("quote_amount") is not None:
                set_manual_quote(obj.pk, values["quote_amount"], request.user)
            elif values.get("tracking"):
                progress_shipment(obj.pk, Shipment.Status.SHIPPED, request.user, values["tracking"])
            elif values.get("delivered"):
                progress_shipment(obj.pk, Shipment.Status.DELIVERED, request.user)
        except ValidationError as error:
            self.message_user(request, error.messages[0], level=messages.ERROR)


@admin.register(ShipmentEvent)
class ShipmentEventAdmin(admin.ModelAdmin):
    list_display = ("shipment", "status", "actor", "created_at")

    def has_change_permission(self, request, obj=None):
        return False

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False
