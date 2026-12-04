from django.db.models import Exists, OuterRef, Prefetch, Sum
from django.urls import path
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_field, PolymorphicProxySerializer
from rest_framework import generics, serializers
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.authentication import enforce_csrf
from apps.catalog.api import CatalogPagination, CategorySerializer, ProductCardSerializer, ProductSerializer
from apps.catalog.selectors import products, public_category_ids
from apps.catalog.models import Category, Product

from .models import Article, ContentPage, HomeSection, Redirect, SEO, Subscriber


class PublicView(APIView):
    authentication_classes = []


class SEOSerializer(serializers.ModelSerializer):
    class Meta:
        model = SEO
        exclude = ("id",)


class SEOView(PublicView):
    @extend_schema(parameters=[OpenApiParameter("path", str)], responses=SEOSerializer)
    def get(self, request):
        path = request.query_params.get("path", "/")
        entry = SEO.objects.filter(path=path[:255]).first()
        if not entry:
            raise NotFound()
        return Response(SEOSerializer(entry).data)


class RedirectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Redirect
        fields = ("destination", "permanent")


class RedirectView(PublicView):
    @extend_schema(parameters=[OpenApiParameter("path", str, required=True)], responses=RedirectSerializer)
    def get(self, request):
        entry = Redirect.objects.filter(source=request.query_params.get("path", "")[:255]).first()
        if not entry:
            raise NotFound()
        return Response(RedirectSerializer(entry).data)


def articles():
    return Article.objects.filter(published=True, published_at__lte=timezone.now()).select_related("topic").prefetch_related("tags")


class ArticleSummary(serializers.ModelSerializer):
    topic = serializers.CharField(source="topic.name")
    tags = serializers.SlugRelatedField(many=True, read_only=True, slug_field="name")

    class Meta:
        model = Article
        fields = ("slug", "title", "summary", "author", "topic", "tags", "image", "published_at", "updated_at")


class ArticleSerializer(ArticleSummary):
    related = serializers.SerializerMethodField()

    class Meta(ArticleSummary.Meta):
        fields = (*ArticleSummary.Meta.fields, "body", "related")

    @extend_schema_field(ArticleSummary(many=True))
    def get_related(self, article):
        return ArticleSummary(articles().filter(pk__in=article.related.values("pk"))[:6], many=True).data


class ArticleList(generics.ListAPIView):
    authentication_classes = []
    serializer_class = ArticleSummary
    pagination_class = CatalogPagination

    def get_queryset(self):
        return articles()


class ArticleDetail(generics.RetrieveAPIView):
    authentication_classes = []
    serializer_class = ArticleSerializer
    lookup_field = "slug"

    def get_queryset(self):
        return articles()


class PageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ContentPage
        fields = ("slug", "title", "body", "updated_at")


class PageView(generics.RetrieveAPIView):
    authentication_classes = []
    serializer_class = PageSerializer
    lookup_field = "slug"
    queryset = ContentPage.objects.filter(published=True)


class SectionSerializer(serializers.ModelSerializer):
    products = serializers.SerializerMethodField()
    categories = serializers.SerializerMethodField()

    class Meta:
        model = HomeSection
        fields = ("id", "kind", "title", "body", "image", "link", "link_label", "products", "categories")

    @extend_schema_field(ProductSerializer(many=True))
    def get_products(self, section):
        serializer = self.context["product_serializer"]
        if section.has_selected_products:
            selected = self.context["selected_products"]
            items = sorted((selected[item.pk] for item in section.selected_products if item.pk in selected),
                           key=lambda item: self.context["product_order"][item.pk])
            return serializer(items[:12], many=True).data

        defaults = self.context["default_products"]
        if section.kind in defaults:
            return defaults[section.kind]
        queryset = products(cards=self.context["cards"])
        if section.kind == HomeSection.Kind.FEATURED:
            queryset = queryset.filter(featured=True)
        elif section.kind == HomeSection.Kind.OFFERS:
            queryset = queryset.filter(discount_price__isnull=False)
        elif section.kind == HomeSection.Kind.BEST:
            from apps.commerce.models import OrderLine, Order
            from django.db.models import OuterRef, Subquery

            sold = OrderLine.objects.filter(variant__product_id=OuterRef("pk"), order__status=Order.Status.DELIVERED)
            totals = sold.order_by().values("variant__product_id").annotate(units=Sum("quantity")).values("units")
            queryset = queryset.annotate(units_sold=Subquery(totals)).filter(units_sold__gt=0).order_by("-units_sold", "-pk")
        elif section.kind != HomeSection.Kind.NEW:
            return []
        defaults[section.kind] = serializer(queryset[:12], many=True).data
        return defaults[section.kind]

    @extend_schema_field(CategorySerializer(many=True))
    def get_categories(self, section):
        return CategorySerializer(section.visible_categories[:12], many=True).data


class CardSectionSerializer(SectionSerializer):
    @extend_schema_field(ProductCardSerializer(many=True))
    def get_products(self, section):
        return super().get_products(section)




@extend_schema(
    parameters=[OpenApiParameter("view", str, enum=["card"])],
    responses=PolymorphicProxySerializer(
        component_name="HomepageSection", serializers=[SectionSerializer, CardSectionSerializer],
        resource_type_field_name=None, many=True,
    ),
)
class HomepageView(generics.ListAPIView):
    authentication_classes = []
    serializer_class = SectionSerializer
    queryset = HomeSection.objects.filter(published=True)

    def list(self, request, *args, **kwargs):
        cards = request.query_params.get("view") == "card"
        visible = public_category_ids()
        assignments = HomeSection.products.through.objects.filter(homesection_id=OuterRef("pk"))
        sections = list(self.get_queryset().annotate(has_selected_products=Exists(assignments)).prefetch_related(
            Prefetch("products", queryset=Product.objects.filter(
                active=True, category_id__in=visible,
            ).only("pk")[:12], to_attr="selected_products"),
            Prefetch("categories", queryset=Category.objects.filter(pk__in=visible)[:12], to_attr="visible_categories"),
        ))
        ids = {product.pk for section in sections for product in section.selected_products}
        selected = list(products(cards=cards).filter(pk__in=ids)) if ids else []
        serializer = CardSectionSerializer if cards else SectionSerializer
        return Response(serializer(sections, many=True, context={
            "cards": cards,
            "product_serializer": ProductCardSerializer if cards else ProductSerializer,
            "selected_products": {product.pk: product for product in selected},
            "product_order": {product.pk: index for index, product in enumerate(selected)},
            "default_products": {},
        }).data)


class SitemapEntry(serializers.Serializer):
    path = serializers.CharField()
    modified = serializers.DateTimeField(allow_null=True)


PAGE_ROOTS = {"about", "contact", "faq", "shipping-policy", "return-policy", "privacy-policy", "terms"}


class SitemapView(PublicView):
    @extend_schema(responses=SitemapEntry(many=True))
    def get(self, request):
        entries = [(path, None) for path in ("/", "/products", "/categories", "/blog")]
        entries.extend((f"/products/{slug}", modified) for slug, modified in Product.objects.filter(
            active=True, category_id__in=public_category_ids(),
        ).values_list("slug", "updated_at"))
        entries.extend((f"/categories/{slug}", None) for slug in Category.objects.filter(pk__in=public_category_ids()).values_list("slug", flat=True))
        entries.extend((f"/blog/{slug}", modified) for slug, modified in articles().values_list("slug", "updated_at"))
        entries.extend((f"/{slug}" if slug in PAGE_ROOTS else f"/pages/{slug}", modified) for slug, modified in
                       ContentPage.objects.filter(published=True).values_list("slug", "updated_at"))
        excluded = set(SEO.objects.filter(robots_index=False).values_list("path", flat=True))
        excluded.update(Redirect.objects.values_list("source", flat=True))
        return Response(SitemapEntry([{"path": path, "modified": modified}
                                      for path, modified in entries if path not in excluded], many=True).data)


class SignupSerializer(serializers.Serializer):
    email = serializers.EmailField()


class NewsletterView(PublicView):
    throttle_scope = "newsletter"

    @extend_schema(request=SignupSerializer, responses={204: None})
    def post(self, request):
        enforce_csrf(request)
        data = SignupSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        if not HomeSection.objects.filter(kind=HomeSection.Kind.NEWSLETTER, published=True).exists():
            raise ValidationError("عضویت در خبرنامه در دسترس نیست.")
        Subscriber.objects.get_or_create(email=data.validated_data["email"].lower())
        return Response(status=204)


urlpatterns = [
    path("seo/", SEOView.as_view()),
    path("redirect/", RedirectView.as_view()),
    path("sitemap/", SitemapView.as_view()),
    path("homepage/", HomepageView.as_view()),
    path("articles/", ArticleList.as_view()),
    path("articles/<str:slug>/", ArticleDetail.as_view()),
    path("pages/<str:slug>/", PageView.as_view()),
    path("newsletter/", NewsletterView.as_view()),
]
