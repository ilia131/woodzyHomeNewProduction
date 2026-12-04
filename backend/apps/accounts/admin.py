from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.forms import BaseUserCreationForm, UserChangeForm

from .models import User, normalize_phone


class PhoneFormMixin:
    def clean_phone(self):
        return normalize_phone(self.cleaned_data["phone"])


class AddUserForm(PhoneFormMixin, BaseUserCreationForm):
    class Meta:
        model = User
        fields = ("phone", "name")


class ChangeUserForm(PhoneFormMixin, UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


@admin.register(User)
class AccountAdmin(UserAdmin):
    add_form = AddUserForm
    form = ChangeUserForm
    ordering = ("phone",)
    search_fields = ("phone", "name")
    list_display = ("phone", "name", "is_active", "is_staff")
    readonly_fields = ("last_login", "date_joined", "email_verified")
    fieldsets = (
        (None, {"fields": ("phone", "password")}),
        ("مشخصات", {"fields": ("name", "email_verified")}),
        ("دسترسی‌ها", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("تاریخ‌ها", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = ((None, {"fields": ("phone", "name", "password1", "password2")}),)
