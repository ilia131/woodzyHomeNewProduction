from django.contrib import admin

from .models import Attribute, Category, Product, ProductAttribute, ProductImage, Review, Variant


class VariantInline(admin.TabularInline):
    model = Variant
    extra = 0


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 0


class ProductAttributeInline(admin.TabularInline):
    model = ProductAttribute
    extra = 0


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "sku", "category", "base_price", "active", "featured")
    list_filter = ("active", "featured", "category")
    search_fields = ("name", "sku")
    inlines = (VariantInline, ProductImageInline, ProductAttributeInline)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "active", "position")
    search_fields = ("name", "slug")


admin.site.register(Attribute)


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ("product", "customer", "rating", "approved", "created_at")
    list_filter = ("approved", "rating")
    search_fields = ("product__name", "body")
