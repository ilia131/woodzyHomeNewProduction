from django.conf import settings
from rest_framework.authentication import CSRFCheck
from rest_framework.exceptions import AuthenticationFailed, PermissionDenied
from rest_framework_simplejwt.authentication import JWTAuthentication
from drf_spectacular.extensions import OpenApiAuthenticationExtension


def enforce_csrf(request):
    check = CSRFCheck(lambda request: None)
    check.process_request(request)
    if check.process_view(request, None, (), {}):
        raise PermissionDenied("اعتبار درخواست تأیید نشد. صفحه را دوباره بارگذاری کنید.")


class CookieJWTAuthentication(JWTAuthentication):
    def authenticate(self, request):
        raw_token = request.COOKIES.get(settings.ACCESS_COOKIE)
        if not raw_token:
            if request.COOKIES.get(settings.REFRESH_COOKIE):
                raise AuthenticationFailed("نشست نیاز به تمدید دارد.")
            return None
        validated = self.get_validated_token(raw_token)
        user = self.get_user(validated)
        enforce_csrf(request)
        return user, validated


class CookieJWTSchema(OpenApiAuthenticationExtension):
    target_class = CookieJWTAuthentication
    name = "cookieJwt"

    def get_security_definition(self, auto_schema):
        return {"type": "apiKey", "in": "cookie", "name": settings.ACCESS_COOKIE}
