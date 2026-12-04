from django.urls import path
from drf_spectacular.utils import extend_schema
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.commerce.models import OrderLine, Order

from .api import CatalogPagination, ProductSerializer
from .selectors import products, public_category_ids
from .models import Review, WishlistItem


class ReviewSerializer(serializers.ModelSerializer):
    author = serializers.SerializerMethodField()

    class Meta:
        model = Review
        fields = ("author", "rating", "body", "created_at")

    def get_author(self, review) -> str:
        return review.customer.name or "خریدار"


class ReviewInputSerializer(serializers.Serializer):
    rating = serializers.IntegerField(min_value=1, max_value=5)
    body = serializers.CharField(max_length=1000)


class ReviewsView(generics.ListAPIView):
    serializer_class = ReviewSerializer
    pagination_class = CatalogPagination
    authentication_classes = []

    def get_queryset(self):
        return Review.objects.filter(
            product__slug=self.kwargs.get("slug"), product__active=True,
            product__category_id__in=public_category_ids(), approved=True,
        ).select_related("customer")


class ReviewWriteView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=ReviewInputSerializer, responses={201: None})
    def post(self, request, slug):
        product = products().filter(slug=slug).first()
        if product is None:
            raise NotFound("محصول پیدا نشد.")
        if not OrderLine.objects.filter(variant__product=product, order__customer=request.user,
                                        order__status=Order.Status.DELIVERED).exists():
            raise ValidationError("برای ثبت دیدگاه، محصول باید به شما تحویل داده شده باشد.")
        serializer = ReviewInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        Review.objects.update_or_create(product=product, customer=request.user,
                                        defaults={**serializer.validated_data, "approved": False})
        return Response(status=201)


class WishlistView(generics.ListAPIView):
    serializer_class = ProductSerializer
    pagination_class = CatalogPagination
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return products().filter(pk__in=WishlistItem.objects.filter(customer=self.request.user).values("product_id"))


class WishlistItemView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=None, responses={204: None})
    def put(self, request, slug):
        product = products().filter(slug=slug).first()
        if product is None:
            raise NotFound("محصول پیدا نشد.")
        WishlistItem.objects.get_or_create(product=product, customer=request.user)
        return Response(status=204)

    @extend_schema(responses={204: None})
    def delete(self, request, slug):
        WishlistItem.objects.filter(product__slug=slug, customer=request.user).delete()
        return Response(status=204)


urlpatterns = [
    path("wishlist/", WishlistView.as_view()),
    path("wishlist/<str:slug>/", WishlistItemView.as_view()),
    path("products/<str:slug>/reviews/", ReviewsView.as_view()),
    path("products/<str:slug>/reviews/submit/", ReviewWriteView.as_view()),
]
