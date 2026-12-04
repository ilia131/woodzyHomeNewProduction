from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.exceptions import NotFound
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.commerce.api import resolve_cart
from apps.commerce.models import Address
from apps.commerce.services import cart_lines

from .services import shipping_quotes


class ShippingQuoteSerializer(serializers.Serializer):
    code = serializers.CharField(source="method.code")
    name = serializers.CharField(source="method.name")
    estimated_days = serializers.IntegerField(source="method.delivery_days")
    amount = serializers.IntegerField(allow_null=True)


class QuoteRequest(serializers.Serializer):
    address = serializers.IntegerField(min_value=1)


class QuotesView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=QuoteRequest, responses=ShippingQuoteSerializer(many=True))
    def post(self, request):
        serializer = QuoteRequest(data=request.data)
        serializer.is_valid(raise_exception=True)
        address = Address.objects.filter(pk=serializer.validated_data["address"], customer=request.user).first()
        if not address:
            raise NotFound("نشانی پیدا نشد.")
        cart = resolve_cart(request)
        lines = list(cart_lines(cart))
        return Response(ShippingQuoteSerializer(list(shipping_quotes(address, lines)) if lines else [], many=True).data)


urlpatterns = [path("quotes/", QuotesView.as_view())]
