from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.inventory.models import Movement
from apps.inventory.services import change_stock

from .models import Category, Product, Variant


class CatalogTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(name="میز", slug="میز")
        self.product = Product.objects.create(name="ميز كوچک", slug="میز-کوچک", sku="PM01",
                                              category=self.category, base_price=300, cost_price=100, active=True)
        self.variant = Variant.objects.create(product=self.product, sku="PM01-N", material="گردو")

    def test_search_variants_and_published_visibility(self):
        change_stock(self.variant.pk, on_hand_delta=4, reason="آزمایش")
        result = self.client.get("/api/v1/catalog/products/", {"q": "میز کوچک"}).json()["results"][0]
        self.assertEqual(result["variants"][0]["available"], 4)
        self.assertEqual(result["variants"][0]["unit_price"], 300)
        self.assertNotIn("cost_price", result)
        self.assertEqual(self.client.get("/api/v1/catalog/products/میز-کوچک/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/catalog/categories/میز/").status_code, 200)
        self.product.active = False
        self.product.save()
        self.assertEqual(self.client.get("/api/v1/catalog/products/میز-کوچک/").status_code, 404)

    def test_stock_changes_are_atomic_and_audited(self):
        change_stock(self.variant.pk, on_hand_delta=5, reason="آزمایش")
        change_stock(self.variant.pk, reserved_delta=4, reason="آزمایش")
        with self.assertRaises(ValidationError):
            change_stock(self.variant.pk, on_hand_delta=-2, reason="آزمایش")
        self.assertEqual(self.variant.stock.available, 1)
        self.assertEqual(Movement.objects.count(), 2)

    def test_wishlist_is_private_and_review_requires_delivery(self):
        from rest_framework.test import APIClient
        from apps.accounts.models import User

        first = User.objects.create_user("09123456789")
        second = User.objects.create_user("09123456780")
        client = APIClient()
        client.force_authenticate(first)
        item = f"/api/v1/catalog/wishlist/{self.product.slug}/"
        self.assertEqual(client.put(item).status_code, 204)
        self.assertEqual(client.put(item).status_code, 204)
        self.assertEqual(client.get("/api/v1/catalog/wishlist/").json()["count"], 1)
        review = f"/api/v1/catalog/products/{self.product.slug}/reviews/submit/"
        self.assertEqual(client.post(review, {"rating": 5, "body": "دیدگاه"}).status_code, 400)
        client.force_authenticate(second)
        self.assertEqual(client.get("/api/v1/catalog/wishlist/").json()["count"], 0)
        self.assertEqual(client.delete(item).status_code, 204)
        client.force_authenticate(first)
        self.assertEqual(client.get("/api/v1/catalog/wishlist/").json()["count"], 1)

    def test_categories_hide_unpublished_branches_and_filter_descendants(self):
        child = Category.objects.create(name="میز کنار", slug="میز-کنار", parent=self.category)
        self.product.category = child
        self.product.save()
        response = self.client.get("/api/v1/catalog/products/", {"category": self.category.slug})
        self.assertEqual(response.json()["count"], 1)
        self.category.active = False
        self.category.save()
        self.assertEqual(self.client.get(f"/api/v1/catalog/categories/{child.slug}/").status_code, 404)
        self.assertEqual(self.client.get("/api/v1/catalog/products/").json()["count"], 0)

    def test_category_cycles_and_cross_category_attributes_are_invalid(self):
        from .models import Attribute, ProductAttribute

        child = Category.objects.create(name="کنار", slug="کنار", parent=self.category)
        self.category.parent = child
        with self.assertRaises(ValidationError):
            self.category.full_clean()
        attribute = Attribute.objects.create(category=child, name="جنس")
        with self.assertRaises(ValidationError):
            ProductAttribute(product=self.product, attribute=attribute, value="چوب").full_clean()
