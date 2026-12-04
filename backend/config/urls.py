from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.db import DatabaseError, connection
from django.urls import include, path
from drf_spectacular.utils import extend_schema
from drf_spectacular.views import SpectacularAPIView, SpectacularRedocView, SpectacularSwaggerView
from rest_framework import serializers
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthSerializer(serializers.Serializer):
    status = serializers.CharField()


class HealthView(APIView):
    authentication_classes = []

    @extend_schema(responses=HealthSerializer)
    def get(self, request):
        return Response({"status": "ok"})


class ReadinessView(HealthView):
    @extend_schema(responses={200: HealthSerializer, 503: HealthSerializer})
    def get(self, request):
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except DatabaseError:
            return Response({"status": "unavailable"}, status=503)
        return Response({"status": "ok"})


admin.site.site_header = "مدیریت خانه اکسوریا"
admin.site.site_title = "خانه اکسوریا"
admin.site.index_title = "مدیریت فروشگاه"

urlpatterns = [
    path("api/v1/auth/", include("apps.accounts.api")),
    path("api/v1/catalog/", include("apps.catalog.api")),
    path("api/v1/catalog/", include("apps.catalog.customer_api")),
    path("api/v1/", include("apps.commerce.api")),
    path("api/v1/payments/", include("apps.payments.api")),
    path("api/v1/shipping/", include("apps.shipping.api")),
    path("api/v1/content/", include("apps.content.api")),
    path("admin/", admin.site.urls),
    path("api/v1/readiness/", ReadinessView.as_view(), name="readiness"),
    path("api/v1/health/", HealthView.as_view(), name="health"),
    path("api/v1/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/v1/docs/", SpectacularSwaggerView.as_view(url_name="schema")),
    path("api/v1/redoc/", SpectacularRedocView.as_view(url_name="schema")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
