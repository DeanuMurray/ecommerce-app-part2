"""
API tests for the eCommerce REST API.

Covers:
- JWT token authentication
- Vendor, Store, Product, and Review endpoints
- Permission enforcement (401/403)
- Verified review logic
- Input validation (400)
"""

from decimal import Decimal

from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Order, OrderItem, Product, Review, Store

User = get_user_model()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_vendor(username="vendor1", password="pass1234"):
    return User.objects.create_user(username=username, password=password, is_vendor=True)


def _make_buyer(username="buyer1", password="pass1234"):
    return User.objects.create_user(username=username, password=password, is_vendor=False)


class APITestBase(APITestCase):
    """Shared setUp used by most test classes."""

    def setUp(self):
        self.client = APIClient()
        self.vendor = _make_vendor()
        self.buyer = _make_buyer()
        self.store = Store.objects.create(vendor=self.vendor, name="Test Store", description="desc")
        self.product = Product.objects.create(
            store=self.store, name="Test Product", description="pd", price=Decimal("9.99"), stock=10
        )

    # JWT helpers
    def _get_token(self, username, password="pass1234"):
        resp = self.client.post("/api/token/", {"username": username, "password": password}, format="json")
        return resp.data.get("access")

    def _auth(self, user):
        token = self._get_token(user.username)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def _clear_auth(self):
        self.client.credentials()


# ---------------------------------------------------------------------------
# 1. JWT Authentication
# ---------------------------------------------------------------------------

class JWTAuthTests(APITestBase):

    def test_obtain_token_valid_credentials(self):
        resp = self.client.post("/api/token/", {"username": "vendor1", "password": "pass1234"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)
        self.assertIn("refresh", resp.data)

    def test_obtain_token_wrong_password(self):
        resp = self.client.post("/api/token/", {"username": "vendor1", "password": "wrong"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_refresh_token(self):
        token_resp = self.client.post("/api/token/", {"username": "vendor1", "password": "pass1234"}, format="json")
        refresh = token_resp.data["refresh"]
        resp = self.client.post("/api/token/refresh/", {"refresh": refresh}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertIn("access", resp.data)


# ---------------------------------------------------------------------------
# 2. Vendor List Endpoint
# ---------------------------------------------------------------------------

class VendorListTests(APITestBase):

    def test_list_vendors_public(self):
        """Anyone can list vendors."""
        resp = self.client.get("/api/vendors/")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)

    def test_list_vendors_returns_only_vendors(self):
        """Only users with is_vendor=True appear."""
        resp = self.client.get("/api/vendors/")
        data = resp.data.get("results", resp.data) if isinstance(resp.data, dict) else list(resp.data)
        usernames = [v["username"] for v in data]
        self.assertIn("vendor1", usernames)
        self.assertNotIn("buyer1", usernames)

    def test_vendor_has_store_count_field(self):
        resp = self.client.get("/api/vendors/")
        data = resp.data.get("results", resp.data) if isinstance(resp.data, dict) else resp.data
        vendor_data = next(v for v in data if v["username"] == "vendor1")
        self.assertIn("store_count", vendor_data)
        self.assertEqual(vendor_data["store_count"], 1)


# ---------------------------------------------------------------------------
# 3. Store Creation and Listing
# ---------------------------------------------------------------------------

class StoreTests(APITestBase):

    def test_list_stores_for_vendor_public(self):
        url = f"/api/vendors/{self.vendor.pk}/stores/"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.data.get("results", resp.data) if isinstance(resp.data, dict) else resp.data
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "Test Store")

    def test_create_store_authenticated_vendor(self):
        """Vendor can create a store under their own ID."""
        self._auth(self.vendor)
        url = f"/api/vendors/{self.vendor.pk}/stores/"
        resp = self.client.post(url, {"name": "New Shop", "description": "fresh"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["vendor"], self.vendor.pk)

    def test_create_store_unauthenticated_returns_401(self):
        url = f"/api/vendors/{self.vendor.pk}/stores/"
        resp = self.client.post(url, {"name": "Sneaky Shop"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_store_as_different_vendor_returns_403(self):
        """A vendor cannot create a store on another vendor's URL."""
        other_vendor = _make_vendor(username="vendor2")
        self._auth(self.vendor)
        url = f"/api/vendors/{other_vendor.pk}/stores/"
        resp = self.client.post(url, {"name": "Hijacked Shop"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_create_store_as_buyer_returns_403(self):
        """Buyers (non-vendor) cannot create stores even when authenticated."""
        self._auth(self.buyer)
        url = f"/api/vendors/{self.vendor.pk}/stores/"
        resp = self.client.post(url, {"name": "Buyer Shop"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_store_detail_public(self):
        url = f"/api/stores/{self.store.pk}/"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["name"], "Test Store")

    def test_store_detail_contains_vendor_username(self):
        url = f"/api/stores/{self.store.pk}/"
        resp = self.client.get(url)
        self.assertEqual(resp.data["vendor_username"], "vendor1")


# ---------------------------------------------------------------------------
# 4. Product Creation and Listing
# ---------------------------------------------------------------------------

class ProductTests(APITestBase):

    def test_list_products_for_store_public(self):
        url = f"/api/stores/{self.store.pk}/products/"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.data.get("results", resp.data) if isinstance(resp.data, dict) else resp.data
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "Test Product")

    def test_create_product_by_store_owner(self):
        """Vendor can add a product to their own store."""
        self._auth(self.vendor)
        url = f"/api/stores/{self.store.pk}/products/"
        resp = self.client.post(
            url, {"name": "Widget", "description": "nice", "price": "4.99", "stock": 3}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["store"], self.store.pk)

    def test_create_product_unauthenticated_returns_401(self):
        url = f"/api/stores/{self.store.pk}/products/"
        resp = self.client.post(url, {"name": "Ghost"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_create_product_by_wrong_vendor_returns_403(self):
        """A vendor cannot add products to another vendor's store."""
        other_vendor = _make_vendor(username="vendor2")
        self._auth(other_vendor)
        url = f"/api/stores/{self.store.pk}/products/"
        resp = self.client.post(
            url, {"name": "Stolen", "price": "1.00", "stock": 1}, format="json"
        )
        self.assertEqual(resp.status_code, status.HTTP_403_FORBIDDEN)

    def test_product_detail_public(self):
        url = f"/api/products/{self.product.pk}/"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["name"], "Test Product")

    def test_product_detail_contains_store_name(self):
        url = f"/api/products/{self.product.pk}/"
        resp = self.client.get(url)
        self.assertEqual(resp.data["store_name"], "Test Store")

    def test_create_product_missing_name_returns_400(self):
        self._auth(self.vendor)
        url = f"/api/stores/{self.store.pk}/products/"
        resp = self.client.post(url, {"price": "2.00", "stock": 1}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", resp.data)


# ---------------------------------------------------------------------------
# 5. Review Endpoints
# ---------------------------------------------------------------------------

class ReviewTests(APITestBase):

    def _make_review(self, buyer=None, content="Nice", rating=5, verified=False):
        buyer = buyer or self.buyer
        return Review.objects.create(
            product=self.product, buyer=buyer, rating=rating, content=content, verified=verified
        )

    def test_list_reviews_public(self):
        self._make_review()
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        data = resp.data.get("results", resp.data) if isinstance(resp.data, dict) else resp.data
        self.assertEqual(len(data), 1)

    def test_create_review_authenticated_buyer(self):
        self._auth(self.buyer)
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.post(url, {"rating": 4, "content": "Good item"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        self.assertEqual(resp.data["buyer"], self.buyer.pk)

    def test_create_review_unauthenticated_returns_401(self):
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.post(url, {"rating": 5, "content": "Great"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_review_verified_when_buyer_has_purchased(self):
        """Review is automatically marked verified if buyer has an OrderItem for the product."""
        order = Order.objects.create(buyer=self.buyer, total=Decimal("9.99"))
        OrderItem.objects.create(
            order=order, product_name=self.product.name,
            product_id=self.product.pk, price=self.product.price, quantity=1
        )
        self._auth(self.buyer)
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.post(url, {"rating": 5, "content": "Bought it!"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        review = Review.objects.get(pk=resp.data["id"])
        self.assertTrue(review.verified)

    def test_review_not_verified_when_buyer_has_not_purchased(self):
        """Review is unverified when buyer has not purchased the product."""
        self._auth(self.buyer)
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.post(url, {"rating": 3, "content": "Never bought"}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_201_CREATED)
        review = Review.objects.get(pk=resp.data["id"])
        self.assertFalse(review.verified)

    def test_create_review_missing_content_returns_400(self):
        self._auth(self.buyer)
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.post(url, {"rating": 5}, format="json")
        self.assertEqual(resp.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("content", resp.data)

    def test_review_buyer_username_in_response(self):
        self._auth(self.buyer)
        url = f"/api/products/{self.product.pk}/reviews/"
        resp = self.client.post(url, {"rating": 5, "content": "Lovely"}, format="json")
        self.assertEqual(resp.data["buyer_username"], "buyer1")
