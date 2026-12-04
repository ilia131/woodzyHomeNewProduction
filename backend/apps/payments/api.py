from django.conf import settings
from django.core.exceptions import ValidationError as ModelValidationError
from django.http import HttpResponseRedirect
from django.urls import path
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.catalog.api import CatalogPagination

from .models import Payment, PaymentProvider
from .services import available_providers, start_payment, verify_payment


class ProviderSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentProvider
        fields = ("code", "name", "kind")


class ProvidersView(generics.ListAPIView):
    authentication_classes = []
    serializer_class = ProviderSerializer

    def get_queryset(self):
        return available_providers()


class PaymentSerializer(serializers.ModelSerializer):
    status_label = serializers.CharField(source="get_status_display")
    order = serializers.UUIDField(source="order.number")

    class Meta:
        model = Payment
        fields = ("reference", "order", "amount", "status", "status_label", "checkout_url", "verified_at")


class PaymentStartSerializer(serializers.Serializer):
    order = serializers.UUIDField()
    provider = serializers.SlugField(max_length=32)
    key = serializers.UUIDField()


class PaymentStartView(APIView):
    throttle_scope = "payment_start"
    permission_classes = [IsAuthenticated]

    @extend_schema(request=PaymentStartSerializer, responses=PaymentSerializer)
    def post(self, request):
        serializer = PaymentStartSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        payload = serializer.validated_data
        try:
            payment = start_payment(request.user, payload["order"], payload["provider"], payload["key"])
        except ModelValidationError as error:
            raise ValidationError(error.messages) from error
        return Response(PaymentSerializer(payment).data)


class PaymentDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PaymentSerializer
    lookup_field = "reference"

    def get_queryset(self):
        return Payment.objects.filter(customer=self.request.user).select_related("order")


class PaymentHistoryView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = PaymentSerializer
    pagination_class = CatalogPagination

    def get_queryset(self):
        return Payment.objects.filter(customer=self.request.user).select_related("order").order_by("-created_at", "-pk")


class ZibalCallbackView(APIView):
    throttle_scope = "gateway_callback"
    authentication_classes = []

    @extend_schema(parameters=[OpenApiParameter("trackId", str, required=True)], responses={302: None})
    def get(self, request):
        track_id = request.query_params.get("trackId", "")
        payment = None
        if track_id.isascii() and track_id.isdecimal() and 0 < len(track_id) <= 19:
            payment = verify_payment("zibal", track_id)
        query = f"?reference={payment.reference}" if payment else ""
        return HttpResponseRedirect(f"{settings.FRONTEND_URL}/payment/result{query}")


urlpatterns = [
    path("methods/", ProvidersView.as_view()),
    path("history/", PaymentHistoryView.as_view()),
    path("start/", PaymentStartView.as_view()),
    path("zibal/callback/", ZibalCallbackView.as_view()),
    path("<uuid:reference>/", PaymentDetailView.as_view()),
]
