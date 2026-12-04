from django.conf import settings
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from .models import User


class AccountsTests(TestCase):
    def setUp(self):
        self.client = APIClient(enforce_csrf_checks=True)
        self.password = "C0lorful walnut chair!"
        response = self.client.get("/api/v1/auth/csrf/")
        self.csrf = {"HTTP_X_CSRFTOKEN": response.json()["token"]}

    def test_register_profile_rotate_logout_and_login(self):
        response = self.client.post("/api/v1/auth/register/", {
            "phone": "+۹۸۹۱۲۳۴۵۶۷۸۹", "name": "نگار", "password": self.password,
        }, **self.csrf)
        self.assertEqual(response.status_code, 201, response.data)
        self.assertTrue(response.cookies[settings.ACCESS_COOKIE]["httponly"])
        self.assertEqual(self.client.get("/api/v1/auth/profile/").json()["phone"], "09123456789")
        old_refresh = self.client.cookies[settings.REFRESH_COOKIE].value
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", **self.csrf).status_code, 204)
        rotated = self.client.cookies[settings.REFRESH_COOKIE].value
        self.assertNotEqual(old_refresh, rotated)
        self.client.cookies[settings.REFRESH_COOKIE] = old_refresh
        self.assertEqual(self.client.post("/api/v1/auth/refresh/", **self.csrf).status_code, 403)
        self.client.cookies[settings.REFRESH_COOKIE] = rotated
        self.assertEqual(self.client.post("/api/v1/auth/logout/", **self.csrf).status_code, 204)
        self.assertEqual(self.client.get("/api/v1/auth/profile/").status_code, 401)
        response = self.client.post("/api/v1/auth/login/", {"phone": "09123456789", "password": self.password},
                                    **self.csrf)
        self.assertEqual(response.status_code, 200)

    def test_csrf_required_for_anonymous_writes(self):
        self.assertEqual(self.client.post("/api/v1/auth/login/").status_code, 403)

    @override_settings(ACCOUNT_EMAIL_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_password_reset(self):
        from django.core import mail
        from urllib.parse import parse_qs, urlsplit

        user = User.objects.create_user("09123456789", self.password, email="customer@example.test", email_verified=True)
        self.assertEqual(self.client.post("/api/v1/auth/password/reset/", {"phone": user.phone},
                                         **self.csrf).status_code, 204)
        params = {key: values[0] for key, values in parse_qs(urlsplit(mail.outbox[0].body.splitlines()[-1]).query).items()}
        params["password"] = "A new password 901!"
        self.assertEqual(self.client.post("/api/v1/auth/password/confirm/", params, **self.csrf).status_code, 204)
        user.refresh_from_db()
        self.assertTrue(user.check_password(params["password"]))
        self.assertEqual(self.client.post("/api/v1/auth/password/confirm/", params, **self.csrf).status_code, 400)

    @override_settings(ACCOUNT_EMAIL_ENABLED=True, EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
    def test_recovery_email_change_requires_password_and_verification(self):
        from django.core import mail
        from urllib.parse import parse_qs, urlsplit

        user = User.objects.create_user("09123456789", self.password)
        self.client.force_authenticate(user)
        profile = "/api/v1/auth/profile/"
        email = {"email": "recovery@example.test"}
        self.assertEqual(self.client.patch(profile, email).status_code, 400)
        response = self.client.patch(profile, {**email, "current_password": self.password})
        self.assertEqual(response.status_code, 200, response.data)
        self.assertFalse(response.data["email_verified"])
        user.refresh_from_db()
        self.assertEqual(self.client.post("/api/v1/auth/email/verify/", **self.csrf).status_code, 204)
        token = parse_qs(urlsplit(mail.outbox[0].body.splitlines()[-1]).query)["token"][0]
        self.assertEqual(self.client.post("/api/v1/auth/email/confirm/", {"token": token}, **self.csrf).status_code, 204)
        user.refresh_from_db()
        self.assertTrue(user.email_verified)
