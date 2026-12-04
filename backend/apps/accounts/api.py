from django.conf import settings
from django.contrib.auth import authenticate, password_validation
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from django.core import signing
from django.utils.crypto import constant_time_compare
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.middleware.csrf import get_token
from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers, status
from rest_framework.exceptions import AuthenticationFailed, ValidationError
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenRefreshSerializer
from rest_framework_simplejwt.settings import api_settings
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.token_blacklist.models import OutstandingToken, BlacklistedToken

from .authentication import enforce_csrf
from .models import User, normalize_phone


class ProfileSerializer(serializers.ModelSerializer):
    current_password = serializers.CharField(write_only=True, required=False, max_length=128, trim_whitespace=False)
    class Meta:
        model = User
        fields = ("phone", "name", "email", "email_verified", "current_password")
        read_only_fields = ("phone", "email_verified")

    def update(self, user, validated_data):
        current = validated_data.pop("current_password", "")
        fields = list(validated_data)
        with transaction.atomic():
            user = User.objects.select_for_update().get(pk=user.pk)
            if "email" in validated_data:
                email = validated_data["email"].lower()
                if email != user.email:
                    if not user.check_password(current):
                        raise ValidationError({"current_password": "برای تغییر ایمیل، گذرواژهٔ کنونی را وارد کنید."})
                    validated_data["email_verified"] = False
                    fields.append("email_verified")
                validated_data["email"] = email
            for field, value in validated_data.items():
                setattr(user, field, value)
            if fields:
                user.save(update_fields=fields)
        return user


class CredentialsSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=32)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)

    def validate_phone(self, value):
        try:
            return normalize_phone(value)
        except DjangoValidationError as error:
            raise ValidationError(error.messages) from error


class RegisterSerializer(CredentialsSerializer):
    name = serializers.CharField(max_length=150)


class CSRFSerializer(serializers.Serializer):
    token = serializers.CharField()


def set_tokens(response, access, refresh):
    for name, value, lifetime in (
        (settings.ACCESS_COOKIE, access, api_settings.ACCESS_TOKEN_LIFETIME),
        (settings.REFRESH_COOKIE, refresh, api_settings.REFRESH_TOKEN_LIFETIME),
    ):
        response.set_cookie(name, value, max_age=int(lifetime.total_seconds()),
                            httponly=True, secure=settings.SESSION_COOKIE_SECURE, samesite="Lax")
    return response


class PublicAccountView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_scope = "account"

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        enforce_csrf(request)


class CSRFView(PublicAccountView):
    @extend_schema(responses=CSRFSerializer)
    def get(self, request):
        return Response({"token": get_token(request)})


class RegisterView(PublicAccountView):
    @extend_schema(request=RegisterSerializer, responses={201: ProfileSerializer})
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        fields = serializer.validated_data
        try:
            password_validation.validate_password(fields["password"], User(phone=fields["phone"], name=fields["name"]))
        except DjangoValidationError as error:
            raise ValidationError({"password": error.messages}) from error
        try:
            with transaction.atomic():
                user = User.objects.create_user(**fields)
        except IntegrityError as error:
            raise ValidationError({"phone": "ثبت این شمارهٔ همراه ممکن نیست."}) from error
        refresh = RefreshToken.for_user(user)
        return set_tokens(Response(ProfileSerializer(user).data, status=201), str(refresh.access_token), str(refresh))


class LoginView(PublicAccountView):
    @extend_schema(request=CredentialsSerializer, responses=ProfileSerializer)
    def post(self, request):
        serializer = CredentialsSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            raise AuthenticationFailed("شمارهٔ همراه یا گذرواژه درست نیست.")
        refresh = RefreshToken.for_user(user)
        return set_tokens(Response(ProfileSerializer(user).data), str(refresh.access_token), str(refresh))


class RefreshView(PublicAccountView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        token = request.COOKIES.get(settings.REFRESH_COOKIE)
        serializer = TokenRefreshSerializer(data={"refresh": token})
        try:
            with transaction.atomic():
                # Serialize reuse of the same refresh token before rotation.
                parsed = RefreshToken(token)
                OutstandingToken.objects.select_for_update().get(jti=parsed[api_settings.JTI_CLAIM])
                serializer.is_valid(raise_exception=True)
        except (TokenError, OutstandingToken.DoesNotExist, ValidationError) as error:
            raise AuthenticationFailed("نشست منقضی شده است.") from error
        return set_tokens(Response(status=204), serializer.validated_data["access"], serializer.validated_data["refresh"])


class LogoutView(PublicAccountView):
    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        token = request.COOKIES.get(settings.REFRESH_COOKIE)
        if token:
            try:
                RefreshToken(token).blacklist()
            except TokenError:
                pass
        response = Response(status=status.HTTP_204_NO_CONTENT)
        response.delete_cookie(settings.ACCESS_COOKIE, samesite="Lax")
        response.delete_cookie(settings.REFRESH_COOKIE, samesite="Lax")
        return response


class ProfileView(generics.RetrieveUpdateAPIView):
    serializer_class = ProfileSerializer
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "patch", "head", "options"]

    def get_object(self):
        return self.request.user


class ResetRequestSerializer(serializers.Serializer):
    phone = serializers.CharField(max_length=32)


class ResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=64)
    token = serializers.CharField(max_length=128)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class ResetRequestView(PublicAccountView):
    @extend_schema(request=ResetRequestSerializer, responses={204: None})
    def post(self, request):
        serializer = ResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            phone = normalize_phone(serializer.validated_data["phone"])
        except DjangoValidationError:
            return Response(status=204)
        user = User.objects.filter(phone=phone, is_active=True, email_verified=True).exclude(email="").first()
        if settings.ACCOUNT_EMAIL_ENABLED and user:
            uid = urlsafe_base64_encode(force_bytes(user.pk))
            token = default_token_generator.make_token(user)
            url = f"{settings.FRONTEND_URL}/account/reset?uid={uid}&token={token}"
            send_mail("بازیابی گذرواژهٔ خانه", f"برای تعیین گذرواژهٔ جدید از این پیوند استفاده کنید:\n{url}",
                      None, [user.email], fail_silently=True)
        return Response(status=204)


class ResetConfirmView(PublicAccountView):
    @extend_schema(request=ResetConfirmSerializer, responses={204: None})
    @transaction.atomic
    def post(self, request):
        serializer = ResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        try:
            user_id = int(urlsafe_base64_decode(values["uid"]))
            user = User.objects.select_for_update().get(pk=user_id, is_active=True)
        except (ValueError, OverflowError, User.DoesNotExist) as error:
            raise ValidationError("پیوند بازیابی معتبر نیست.") from error
        if not default_token_generator.check_token(user, values["token"]):
            raise ValidationError("پیوند بازیابی معتبر نیست.")
        try:
            password_validation.validate_password(values["password"], user)
        except DjangoValidationError as error:
            raise ValidationError({"password": error.messages}) from error
        user.set_password(values["password"])
        user.save(update_fields=["password"])
        BlacklistedToken.objects.bulk_create([
            BlacklistedToken(token=token) for token in OutstandingToken.objects.filter(user=user,
                                                                                      blacklistedtoken__isnull=True)
        ], ignore_conflicts=True)
        return Response(status=204)


VERIFICATION_SALT = "khaneh.account.email"


class EmailVerificationView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "account_email"

    @extend_schema(request=None, responses={204: None})
    def post(self, request):
        user = request.user
        if not settings.ACCOUNT_EMAIL_ENABLED or not user.email:
            raise ValidationError("برای تأیید، سرویس ایمیل باید فعال و نشانی ایمیل ثبت شده باشد.")
        token = signing.dumps({"id": user.pk, "email": user.email, "session": user.get_session_auth_hash()},
                              salt=VERIFICATION_SALT)
        sent = send_mail("تأیید ایمیل خانه اکسوریا",
                         f"نشانی ایمیل خود را تأیید کنید:\n{settings.FRONTEND_URL}/account/verify-email?token={token}",
                         None, [user.email], fail_silently=True)
        if not sent:
            raise ValidationError("ارسال ایمیل انجام نشد. دوباره تلاش کنید.")
        return Response(status=204)


class EmailTokenSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=800)


class EmailConfirmView(PublicAccountView):
    @extend_schema(request=EmailTokenSerializer, responses={204: None})
    @transaction.atomic
    def post(self, request):
        serializer = EmailTokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            data = signing.loads(serializer.validated_data["token"], salt=VERIFICATION_SALT, max_age=3600)
            user = User.objects.select_for_update().get(pk=data["id"], is_active=True, email=data["email"])
        except (signing.BadSignature, User.DoesNotExist) as error:
            raise ValidationError("پیوند تأیید ایمیل معتبر نیست.") from error
        if not constant_time_compare(data["session"], user.get_session_auth_hash()):
            raise ValidationError("پیوند تأیید ایمیل معتبر نیست.")
        user.email_verified = True
        user.save(update_fields=["email_verified"])
        return Response(status=204)


class PasswordChangeSerializer(serializers.Serializer):
    current = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)
    password = serializers.CharField(max_length=128, trim_whitespace=False, write_only=True)


class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "account"

    @extend_schema(request=PasswordChangeSerializer, responses={204: None})
    @transaction.atomic
    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.select_for_update().get(pk=request.user.pk)
        current, password = (serializer.validated_data[field] for field in ("current", "password"))
        if not user.check_password(current):
            raise ValidationError("گذرواژهٔ کنونی درست نیست.")
        try:
            password_validation.validate_password(password, user)
        except DjangoValidationError as error:
            raise ValidationError({"password": error.messages}) from error
        user.set_password(password)
        user.save(update_fields=["password"])
        BlacklistedToken.objects.bulk_create([
            BlacklistedToken(token=token) for token in OutstandingToken.objects.filter(user=user,
                                                                                      blacklistedtoken__isnull=True)
        ], ignore_conflicts=True)
        refresh = RefreshToken.for_user(user)
        return set_tokens(Response(status=204), str(refresh.access_token), str(refresh))


urlpatterns = [
    path("csrf/", CSRFView.as_view()),
    path("register/", RegisterView.as_view()),
    path("login/", LoginView.as_view()),
    path("refresh/", RefreshView.as_view()),
    path("logout/", LogoutView.as_view()),
    path("password/change/", PasswordChangeView.as_view()),
    path("password/reset/", ResetRequestView.as_view()),
    path("password/confirm/", ResetConfirmView.as_view()),
    path("email/verify/", EmailVerificationView.as_view()),
    path("email/confirm/", EmailConfirmView.as_view()),
    path("profile/", ProfileView.as_view()),
]
