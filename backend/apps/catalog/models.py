from pathlib import Path
from uuid import uuid4

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator
from django.db import models


def upload_image(instance, filename):
    return f"catalog/{uuid4().hex}{Path(filename).suffix.lower()}"


def validate_image(image):
    if image.size > 5 * 1024 * 1024:
        raise ValidationError("حجم تصویر باید کمتر از پنج مگابایت باشد.")


def image_field():
    return models.ImageField(upload_to=upload_image, blank=True, validators=[
        FileExtensionValidator(["jpeg", "jpg", "png", "webp"]), validate_image,
    ])


class Category(models.Model):
    name = models.CharField(max_length=150)
    slug = models.SlugField(max_length=160, unique=True, allow_unicode=True)
    parent = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT, related_name="children")
    description = models.TextField(blank=True)
    image = image_field()
    position = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ("position", "pk")

    def clean(self):
        visited = {self.pk} if self.pk else set()
        category = self.parent
        while category:
            if category.pk in visited:
                raise ValidationError({"parent": "دسته‌بندی نمی‌تواند زیرمجموعهٔ خودش باشد."})
            visited.add(category.pk)
            category = category.parent

    def __str__(self):
        return self.name


class Attribute(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="attributes")
    name = models.CharField(max_length=100)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("category", "name"), name="category_attribute_unique")]

    def __str__(self):
        return self.name


class Product(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True, allow_unicode=True)
    sku = models.CharField(max_length=64, unique=True)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    brand = models.CharField(max_length=100, blank=True)
    short_description = models.CharField(max_length=350, blank=True)
    description = models.TextField(blank=True)
    base_price = models.PositiveBigIntegerField()
    discount_price = models.PositiveBigIntegerField(null=True, blank=True)
    cost_price = models.PositiveBigIntegerField(default=0)
    active = models.BooleanField(default=False)
    featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [models.CheckConstraint(
            condition=models.Q(discount_price__isnull=True) | models.Q(discount_price__lt=models.F("base_price")),
            name="product_discount_below_base",
        )]

    def __str__(self):
        return self.name


class Variant(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="variants")
    sku = models.CharField(max_length=64, unique=True)
    color = models.CharField(max_length=80, blank=True)
    material = models.CharField(max_length=80, blank=True)
    size = models.CharField(max_length=80, blank=True)
    price = models.PositiveBigIntegerField(null=True, blank=True)
    weight_grams = models.PositiveIntegerField(default=0)
    length_cm = models.PositiveIntegerField(default=0)
    width_cm = models.PositiveIntegerField(default=0)
    height_cm = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    @property
    def unit_price(self):
        if self.price is not None:
            return self.price
        return self.product.discount_price if self.product.discount_price is not None else self.product.base_price

    def __str__(self):
        return self.sku


class ProductAttribute(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="specifications")
    attribute = models.ForeignKey(Attribute, on_delete=models.PROTECT)
    value = models.CharField(max_length=200)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("product", "attribute"), name="product_attribute_unique")]

    def clean(self):
        if self.product_id and self.attribute_id and self.product.category_id != self.attribute.category_id:
            raise ValidationError({"attribute": "این ویژگی به دستهٔ محصول تعلق ندارد."})


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="images")
    variant = models.ForeignKey(Variant, on_delete=models.CASCADE, null=True, blank=True)
    image = image_field()
    alt = models.CharField(max_length=160, blank=True)
    position = models.PositiveIntegerField(default=0)
    main = models.BooleanField(default=False)

    class Meta:
        ordering = ("-main", "position", "pk")
        constraints = [models.UniqueConstraint(fields=("product",), condition=models.Q(main=True), name="one_main_image")]

    def clean(self):
        if not self.image:
            raise ValidationError({"image": "انتخاب تصویر الزامی است."})
        if self.variant_id and self.variant.product_id != self.product_id:
            raise ValidationError({"variant": "این گونه به محصول تعلق ندارد."})


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="reviews")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    body = models.CharField(max_length=1000)
    approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at", "-pk")
        constraints = [
            models.UniqueConstraint(fields=("product", "customer"), name="review_one_per_customer"),
            models.CheckConstraint(condition=models.Q(rating__range=(1, 5)), name="review_valid_rating"),
        ]


class WishlistItem(models.Model):
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=("customer", "product"), name="wishlist_product_unique")]
