from collections import defaultdict

from django.db import models

from .models import Category, Product, ProductImage, Variant


def public_category_ids(root_slug=None):
    children = defaultdict(list)
    slugs = {}
    for pk, parent, slug in Category.objects.filter(active=True).values_list("pk", "parent_id", "slug"):
        children[parent].append(pk)
        slugs[slug] = pk
    public = set()
    pending = children[None][:]
    while pending:
        pk = pending.pop()
        if pk not in public:
            public.add(pk)
            pending.extend(children[pk])
    if root_slug is None:
        return public
    root = slugs.get(root_slug)
    if root not in public:
        return set()
    branch = {root}
    pending = children[root][:]
    while pending:
        pk = pending.pop()
        if pk not in branch:
            branch.add(pk)
            pending.extend(children[pk])
    return branch


def products(category=None, *, cards=False):
    from django.db.models import Prefetch

    variants = Variant.objects.filter(active=True).select_related("stock", "product").order_by("pk")
    images = ProductImage.objects.filter(models.Q(variant__isnull=True) | models.Q(variant__active=True))
    queryset = Product.objects.filter(active=True, category_id__in=public_category_ids(category))
    if cards:
        return queryset.only("name", "slug", "brand", "base_price", "discount_price").prefetch_related(
            Prefetch("variants", queryset=variants.select_related(None).select_related("stock").only(
                "product_id", "price", "stock__on_hand", "stock__reserved",
            ), to_attr="public_variants"),
            Prefetch("images", queryset=images.only("product_id", "image", "alt")[:1], to_attr="card_images"),
        )
    return queryset.select_related("category").prefetch_related(
        Prefetch("variants", queryset=variants, to_attr="public_variants"),
        Prefetch("images", queryset=images), "specifications__attribute",
    )
