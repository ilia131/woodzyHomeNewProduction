from django.contrib import admin

from .models import Article, ContentPage, HomeSection, Redirect, SEO, Subscriber, Tag, Topic


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("title", "author", "topic", "published", "published_at")
    list_filter = ("published", "topic")
    search_fields = ("title", "summary")
    filter_horizontal = ("tags", "related")


@admin.register(ContentPage)
class PageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "published")
    search_fields = ("title", "slug")


@admin.register(HomeSection)
class SectionAdmin(admin.ModelAdmin):
    list_display = ("title", "kind", "position", "published")
    list_filter = ("kind", "published")
    filter_horizontal = ("products", "categories")


@admin.register(SEO)
class SEOAdmin(admin.ModelAdmin):
    list_display = ("path", "meta_title", "robots_index", "robots_follow")
    search_fields = ("path", "meta_title")


admin.site.register(Redirect)
admin.site.register(Subscriber)
admin.site.register(Tag)
admin.site.register(Topic)
