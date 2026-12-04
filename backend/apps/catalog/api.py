from django.db import models
from django.db.models import CharField, Value
from django.db.models.functions import Replace
from django.urls import path
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics, serializers
from rest_framework.pagination import PageNumberPagination

from .models import Category, Product, ProductAttribute, ProductImage, Variant
from .selectors import products, public_category_ids


class CatalogPagination(PageNumberPagination):
    page_size = 24


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ("id", "name", "slug", "parent", "description", "image")


class VariantSerializer(serializers.ModelSerializer):
    unit_price = serializers.IntegerField()
    available = serializers.IntegerField(source="stock.available", default=0)

    class Meta:
        model = Variant
        fields = ("id", "sku", "color", "material", "size", "unit_price", "available",
                  "weight_grams", "length_cm", "width_cm", "height_cm")


class ImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ("image", "alt", "main", "variant")


class SpecificationSerializer(serializers.ModelSerializer):
    name = serializers.CharField(source="attribute.name")

    class Meta:
        model = ProductAttribute
        fields = ("name", "value")


class ProductSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(read_only=True, slug_field="slug")
    variants = VariantSerializer(source="public_variants", many=True)
    images = ImageSerializer(many=True)
    specifications = SpecificationSerializer(many=True)

    class Meta:
        model = Product
        fields = ("name", "slug", "sku", "category", "brand", "short_description",
                  "description", "base_price", "discount_price", "featured", "variants",
                  "images", "specifications")


class CardVariantSerializer(serializers.Serializer):
    unit_price = serializers.IntegerField()
    available = serializers.IntegerField(source="stock.available", default=0)


class CardImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ("image", "alt")


class ProductCardSerializer(serializers.ModelSerializer):
    variants = CardVariantSerializer(source="public_variants", many=True)
    images = CardImageSerializer(source="card_images", many=True)

    class Meta:
        model = Product
        fields = ("name", "slug", "brand", "base_price", "variants", "images")


class ProductPagination(CatalogPagination):
    page_size_query_param = "limit"
    max_page_size = CatalogPagination.page_size


class CategoryList(generics.ListAPIView):
    authentication_classes = []
    serializer_class = CategorySerializer
    def get_queryset(self):
        return Category.objects.filter(pk__in=public_category_ids())


class CategoryDetail(generics.RetrieveAPIView):
    authentication_classes = []
    serializer_class = CategorySerializer
    def get_queryset(self):
        return Category.objects.filter(pk__in=public_category_ids())
    lookup_field = "slug"


@extend_schema(parameters=[
    OpenApiParameter("q", str, description="جست‌وجوی نام یا شناسه"),
    OpenApiParameter("category", str, description="نامک دسته‌بندی"),
    OpenApiParameter("view", str, enum=["card"], description="نمای سبک کارت محصول"),
    OpenApiParameter("featured", str, enum=["1"], description="فقط محصولات منتخب"),
])
class ProductList(generics.ListAPIView):
    authentication_classes = []
    serializer_class = ProductSerializer
    pagination_class = ProductPagination

    def get_serializer_class(self):
        if self.request and self.request.query_params.get("view") == "card":
            return ProductCardSerializer
        return ProductSerializer

    def get_queryset(self):
        category = self.request.query_params.get("category", "")[:160] or None
        queryset = products(category, cards=self.request.query_params.get("view") == "card")
        if self.request.query_params.get("featured") == "1":
            queryset = queryset.filter(featured=True)
        if query := self.request.query_params.get("q", "").strip()[:100]:
            query = query.translate(str.maketrans("يك", "یک"))
            queryset = queryset.annotate(search_name=Replace(
                Replace("name", Value("ي"), Value("ی")), Value("ك"), Value("ک"), output_field=CharField()
            )).filter(models.Q(search_name__icontains=query) | models.Q(sku__iexact=query))
        return queryset


class ProductDetail(generics.RetrieveAPIView):
    authentication_classes = []
    serializer_class = ProductSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return products()


urlpatterns = [
    path("categories/", CategoryList.as_view()),
    path("categories/<str:slug>/", CategoryDetail.as_view()),
    path("products/", ProductList.as_view()),
    path("products/<str:slug>/", ProductDetail.as_view()),
]
