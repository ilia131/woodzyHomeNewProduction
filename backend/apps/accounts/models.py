import re

from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.contrib.auth.models import PermissionsMixin
from django.core.exceptions import ValidationError
from django.db import models


def normalize_phone(value):
    value = value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
    value = re.sub(r"[\s()-]", "", value)
    for prefix in ("+98", "0098", "98"):
        if value.startswith(prefix):
            value = "0" + value[len(prefix):]
            break
    if not re.fullmatch(r"09[0-9]{9}", value):
        raise ValidationError("شمارهٔ همراه معتبر نیست.")
    return value


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, phone, password=None, **fields):
        user = self.model(phone=normalize_phone(phone), **fields)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, phone, password=None, **fields):
        fields.setdefault("is_staff", True)
        fields.setdefault("is_superuser", True)
        if not fields["is_staff"] or not fields["is_superuser"]:
            raise ValueError("دسترسی مدیر الزامی است.")
        return self.create_user(phone, password, **fields)

    def get_by_natural_key(self, username):
        try:
            return self.get(phone=normalize_phone(username))
        except ValidationError as error:
            raise self.model.DoesNotExist from error


class User(AbstractBaseUser, PermissionsMixin):
    phone = models.CharField("شمارهٔ همراه", max_length=11, unique=True)
    name = models.CharField("نام", max_length=150, blank=True)
    email = models.EmailField("ایمیل", blank=True)
    email_verified = models.BooleanField("ایمیل تأیید شده", default=False)
    is_staff = models.BooleanField("دسترسی به مدیریت", default=False)
    is_active = models.BooleanField("فعال", default=True)
    date_joined = models.DateTimeField("تاریخ عضویت", auto_now_add=True)
    objects = UserManager()
    USERNAME_FIELD = "phone"

    def __str__(self):
        return self.phone
