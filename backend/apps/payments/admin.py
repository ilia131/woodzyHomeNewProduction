from django.contrib import admin

from .models import Payment, PaymentEvent, PaymentProvider, PaymentRefund


@admin.register(PaymentProvider)
class ProviderAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "active")
    list_filter = ("active", "kind")
    search_fields = ("code", "name")


class ReadOnlyAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Payment)
class PaymentAdmin(ReadOnlyAdmin):
    list_display = ("reference", "order", "provider", "amount", "status", "created_at")
    list_filter = ("status", "provider")
    search_fields = ("reference", "provider_reference", "transaction_id")


admin.site.register(PaymentEvent, ReadOnlyAdmin)
admin.site.register(PaymentRefund, ReadOnlyAdmin)
