from uuid import UUID

from django.conf import settings
from django.core.exceptions import ValidationError as ModelValidationError
from django.db import transaction
from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.authentication import enforce_csrf
from apps.accounts.models import normalize_phone
from apps.catalog.models import Variant
from apps.catalog.api import CatalogPagination
from apps.shipping.serializers import ShipmentSerializer

from .models import Address, Cart, Coupon, Order, OrderLine
from .services import add_quantity, cart_lines, checkout, coupon_discount, customer_cart, set_quantity, transition_order

GUEST_COOKIE = "khaneh_cart"


def guest_token(request):
    try:
        return UUID(request.COOKIES.get(GUEST_COOKIE, ""))
    except ValueError:
        return None


def resolve_cart(request):
    token = guest_token(request)
    if request.user.is_authenticated:
        return customer_cart(request.user, token)
    return Cart.objects.filter(token=token, customer__isnull=True).first() if token else None


class AddressSerializer(serializers.ModelSerializer):
    class Meta:
        model = Address
        fields = ("id", "recipient", "phone", "province", "city", "postal_code", "line")

    def validate_phone(self, value):
        try:
            return normalize_phone(value)
        except ModelValidationError as error:
            raise ValidationError(error.messages) from error

    def validate_postal_code(self, value):
        normalized = value.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789"))
        if len(normalized) != 10 or not normalized.isascii() or not normalized.isdecimal():
            raise ValidationError("کد پستی باید ده رقم باشد.")
        return normalized


class AddressesView(generics.ListCreateAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AddressSerializer

    def get_queryset(self):
        return Address.objects.filter(customer=self.request.user).order_by("pk")

    def perform_create(self, serializer):
        serializer.save(customer=self.request.user)


class AddressView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = AddressSerializer

    def get_queryset(self):
        return Address.objects.filter(customer=self.request.user)


class CartLineSerializer(serializers.Serializer):
    variant = serializers.IntegerField(source="variant_id")
    name = serializers.CharField(source="variant.product.name")
    slug = serializers.CharField(source="variant.product.slug")
    sku = serializers.CharField(source="variant.sku")
    quantity = serializers.IntegerField()
    unit_price = serializers.IntegerField(source="variant.unit_price")


class CartSerializer(serializers.Serializer):
    lines = CartLineSerializer(many=True)
    subtotal = serializers.IntegerField()
    discount = serializers.IntegerField()
    total = serializers.IntegerField()
    coupon = serializers.CharField(allow_blank=True)


def cart_data(cart):
    lines = list(cart_lines(cart)) if cart else []
    subtotal = sum(line.quantity * line.variant.unit_price for line in lines)
    coupon = cart.coupon if cart and cart.coupon_id else None
    discount = coupon_discount(coupon, subtotal)
    return CartSerializer({
        "lines": lines, "subtotal": subtotal, "discount": discount,
        "total": subtotal - discount, "coupon": coupon.code if coupon else "",
    }).data


class CartUpdateSerializer(serializers.Serializer):
    variant = serializers.IntegerField(min_value=1)
    quantity = serializers.IntegerField(min_value=0, max_value=99)


class CouponSerializer(serializers.Serializer):
    code = serializers.CharField(max_length=32, allow_blank=True)


class CartView(APIView):
    @extend_schema(responses=CartSerializer)
    def get(self, request):
        return Response(cart_data(resolve_cart(request)))

    @extend_schema(request=CartUpdateSerializer, responses=CartSerializer)
    def post(self, request):
        return self.mutate(request, add_quantity)

    @extend_schema(request=CartUpdateSerializer, responses=CartSerializer)
    def put(self, request):
        return self.mutate(request, set_quantity)

    @transaction.atomic
    def mutate(self, request, action):
        enforce_csrf(request)
        serializer = CartUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        values = serializer.validated_data
        variant = Variant.objects.select_related("product__category", "stock").filter(pk=values["variant"]).first()
        if variant is None:
            raise NotFound("محصول پیدا نشد.")
        cart = resolve_cart(request) or Cart.objects.create()
        try:
            action(cart, variant, values["quantity"])
        except ModelValidationError as error:
            raise ValidationError(error.messages) from error
        response = Response(cart_data(cart))
        if not request.user.is_authenticated:
            response.set_cookie(GUEST_COOKIE, str(cart.token), max_age=60 * 60 * 24 * 30,
                                httponly=True, secure=settings.SESSION_COOKIE_SECURE, samesite="Lax")
        return response


class CartCouponView(APIView):
    @extend_schema(request=CouponSerializer, responses=CartSerializer)
    @transaction.atomic
    def put(self, request):
        enforce_csrf(request)
        serializer = CouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        cart = resolve_cart(request)
        if cart is None:
            raise ValidationError("سبد خرید خالی است.")
        cart = Cart.objects.select_for_update().get(pk=cart.pk)
        code = serializer.validated_data["code"]
        coupon = Coupon.objects.filter(code=code).first() if code else None
        if code and not coupon_discount(coupon, cart_data(cart)["subtotal"]):
            raise ValidationError("کد تخفیف معتبر نیست.")
        cart.coupon = coupon
        cart.save(update_fields=["coupon"])
        return Response(cart_data(cart))


class OrderLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderLine
        fields = ("product_snapshot", "variant_snapshot", "unit_price", "quantity")


class OrderSerializer(serializers.ModelSerializer):
    shipment = ShipmentSerializer(read_only=True, allow_null=True)
    lines = OrderLineSerializer(many=True)
    status_label = serializers.CharField(source="get_status_display")

    class Meta:
        model = Order
        fields = ("number", "status", "status_label", "subtotal", "discount", "shipping_cost",
                  "total", "shipping_address", "lines", "created_at", "expires_at", "shipment")


class CheckoutSerializer(serializers.Serializer):
    address = serializers.IntegerField(min_value=1)
    key = serializers.UUIDField()
    shipping_method = serializers.SlugField(max_length=40)


class CheckoutView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=CheckoutSerializer, responses={200: OrderSerializer, 201: OrderSerializer})
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resolve_cart(request)
        try:
            order, created = checkout(customer=request.user, address_id=serializer.validated_data["address"],
                                      key=serializer.validated_data["key"],
                                      shipping_method=serializer.validated_data["shipping_method"])
        except ModelValidationError as error:
            raise ValidationError(error.messages) from error
        return Response(OrderSerializer(order).data, status=201 if created else 200)


class OrdersView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    pagination_class = CatalogPagination
    serializer_class = OrderSerializer

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user).select_related("shipment").prefetch_related("lines", "shipment__events")


class OrderView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer
    lookup_field = "number"

    def get_queryset(self):
        return Order.objects.filter(customer=self.request.user).select_related("shipment").prefetch_related("lines", "shipment__events")


class OrderCancelView(OrderView):
    http_method_names = ["post", "options"]

    @extend_schema(request=None, responses=OrderSerializer)
    def post(self, request, number):
        order = self.get_object()
        try:
            order = transition_order(order.pk, Order.Status.CANCELLED, actor=request.user)
        except ModelValidationError as error:
            raise ValidationError(error.messages) from error
        return Response(OrderSerializer(order).data)


urlpatterns = [
    path("addresses/", AddressesView.as_view()),
    path("addresses/<int:pk>/", AddressView.as_view()),
    path("cart/", CartView.as_view()),
    path("cart/coupon/", CartCouponView.as_view()),
    path("checkout/", CheckoutView.as_view()),
    path("orders/", OrdersView.as_view()),
    path("orders/<uuid:number>/", OrderView.as_view()),
    path("orders/<uuid:number>/cancel/", OrderCancelView.as_view()),
]
