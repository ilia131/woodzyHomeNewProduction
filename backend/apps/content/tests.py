from datetime import timedelta

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.utils import timezone

from .models import Article, ContentPage, HomeSection, Redirect, SEO, Subscriber, Topic


class ContentTests(TestCase):
    def test_publication_sitemap_robots_and_metadata(self):
        topic = Topic.objects.create(name="چوب", slug="چوب")
        for slug, date in (("آماده", timezone.now()), ("آینده", timezone.now() + timedelta(days=3))):
            Article.objects.create(slug=slug, title=slug, topic=topic, author="تحریریه", body="متن",
                                   published=True, published_at=date)
        ContentPage.objects.create(slug="faq", title="پرسش‌ها", published=True, body="پاسخ‌ها")
        SEO.objects.create(path="/faq", robots_index=False, meta_title="پرسش‌ها")
        self.assertEqual(self.client.get("/api/v1/content/articles/آینده/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/content/articles/آماده/").status_code, 200)
        self.assertFalse(self.client.get("/api/v1/content/seo/", {"path": "/faq"}).json()["robots_index"])
        paths = {item["path"] for item in self.client.get("/api/v1/content/sitemap/").json()}
        self.assertIn("/blog/آماده", paths)
        self.assertNotIn("/blog/آینده", paths)
        self.assertNotIn("/faq", paths)

    def test_redirect_safety(self):
        Redirect.objects.create(source="/old", destination="/new")
        for target in ("/old", "//example.test"):
            with self.assertRaises(ValidationError):
                Redirect(source="/new", destination=target).full_clean()
        self.assertEqual(self.client.get("/api/v1/content/redirect/", {"path": "/old"}).json()["destination"], "/new")

    def test_newsletter_subscription_is_idempotent(self):
        HomeSection.objects.create(kind=HomeSection.Kind.NEWSLETTER, title="خبرنامه", published=True)
        for email in ("A@example.test", "a@example.test"):
            self.assertEqual(self.client.post("/api/v1/content/newsletter/", {"email": email}).status_code, 204)
        self.assertEqual(Subscriber.objects.count(), 1)
