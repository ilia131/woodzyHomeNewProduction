from django.core.exceptions import ValidationError
from django.db import models

from apps.catalog.models import Category, Product, image_field


def validate_local_path(value):
    if not value.startswith("/") or value.startswith("//") or "\\" in value or any(c.isspace() for c in value):
        raise ValidationError("مسیر باید یک نشانی داخلی معتبر باشد.")


class SEO(models.Model):
    path = models.CharField(max_length=255, unique=True, validators=[validate_local_path])
    meta_title = models.CharField(max_length=160, blank=True)
    meta_description = models.CharField(max_length=320, blank=True)
    canonical_url = models.URLField(blank=True)
    focus_keyword = models.CharField(max_length=100, blank=True)
    og_title = models.CharField(max_length=160, blank=True)
    og_description = models.CharField(max_length=320, blank=True)
    og_image = image_field()
    twitter_title = models.CharField(max_length=160, blank=True)
    twitter_description = models.CharField(max_length=320, blank=True)
    robots_index = models.BooleanField(default=True)
    robots_follow = models.BooleanField(default=True)
    structured_data = models.JSONField(default=dict, blank=True)
    schema_type = models.CharField(max_length=80, blank=True)

    def __str__(self):
        return self.path


class Redirect(models.Model):
    source = models.CharField(max_length=255, unique=True, validators=[validate_local_path])
    destination = models.CharField(max_length=255, validators=[validate_local_path])
    permanent = models.BooleanField(default=True)

    def clean(self):
        if self.source == self.destination:
            raise ValidationError({"destination": "مبدأ و مقصد باید متفاوت باشند."})
        seen = {self.source}
        target = self.destination
        while target:
            if target in seen:
                raise ValidationError({"destination": "زنجیرهٔ تغییر مسیر حلقه دارد."})
            seen.add(target)
            target = Redirect.objects.filter(source=target).values_list("destination", flat=True).first()


class Topic(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(allow_unicode=True, unique=True)

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=80, unique=True)

    def __str__(self):
        return self.name


class Article(models.Model):
    slug = models.SlugField(allow_unicode=True, unique=True, max_length=180)
    title = models.CharField(max_length=200)
    summary = models.CharField(max_length=350, blank=True)
    body = models.TextField()
    author = models.CharField(max_length=120)
    topic = models.ForeignKey(Topic, on_delete=models.PROTECT)
    tags = models.ManyToManyField(Tag, blank=True)
    related = models.ManyToManyField("self", symmetrical=False, blank=True)
    image = image_field()
    published = models.BooleanField(default=False)
    published_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ("-published_at", "-pk")

    def clean(self):
        if self.published and not self.published_at:
            raise ValidationError({"published_at": "زمان انتشار الزامی است."})

    def __str__(self):
        return self.title


class ContentPage(models.Model):
    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=160)
    body = models.TextField()
    published = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title


class HomeSection(models.Model):
    class Kind(models.TextChoices):
        HERO = "hero", "بنر اصلی"
        CATEGORIES = "categories", "دسته‌بندی‌ها"
        FEATURED = "featured", "محصولات منتخب"
        NEW = "new", "تازه‌ها"
        BEST = "best", "پرفروش‌ها"
        OFFERS = "offers", "پیشنهادهای ویژه"
        COLLECTION = "collection", "مجموعه‌ها"
        PROMOTION = "promotion", "بنر تبلیغاتی"
        BLOG = "blog", "مجله"
        TESTIMONIAL = "testimonial", "نظر مشتری"
        NEWSLETTER = "newsletter", "خبرنامه"

    kind = models.CharField(max_length=15, choices=Kind)
    title = models.CharField(max_length=180)
    body = models.TextField(blank=True)
    image = image_field()
    link = models.CharField(max_length=255, blank=True, validators=[validate_local_path])
    link_label = models.CharField(max_length=80, blank=True)
    products = models.ManyToManyField(Product, blank=True)
    categories = models.ManyToManyField(Category, blank=True)
    position = models.PositiveSmallIntegerField(default=0)
    published = models.BooleanField(default=False)

    class Meta:
        ordering = ("position", "pk")

    def __str__(self):
        return self.title


class Subscriber(models.Model):
    email = models.EmailField(unique=True)
    created_at = models.DateTimeField(auto_now_add=True)
