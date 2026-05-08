from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Store, Product, Review, OrderItem
from .serializers import VendorSerializer, StoreSerializer, ProductSerializer, ReviewSerializer

User = get_user_model()


class IsVendorOrReadOnly(permissions.BasePermission):
    """Allow only vendor users to write; anyone can read."""

    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return request.user.is_authenticated and request.user.is_vendor


# ── Vendors ──────────────────────────────────────────────────────────────────

class VendorListView(generics.ListAPIView):
    """GET /api/vendors/ — list all vendor users."""
    serializer_class = VendorSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        return User.objects.filter(is_vendor=True)


class VendorStoreListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/vendors/{vendor_id}/stores/ — list stores for a vendor
    POST /api/vendors/{vendor_id}/stores/ — create a store (authenticated vendor only, own account)
    """
    serializer_class = StoreSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        return Store.objects.filter(vendor_id=self.kwargs['vendor_id'])

    def perform_create(self, serializer):
        vendor = User.objects.get(pk=self.kwargs['vendor_id'])
        if vendor != self.request.user or not self.request.user.is_vendor:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only create stores for your own account.")
        serializer.save(vendor=self.request.user)


# ── Stores ────────────────────────────────────────────────────────────────────

class StoreDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/PATCH/DELETE /api/stores/{store_id}/"""
    queryset = Store.objects.all()
    serializer_class = StoreSerializer
    permission_classes = [IsVendorOrReadOnly]

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_update(self, serializer):
        if serializer.instance.vendor != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only edit your own stores.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.vendor != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only delete your own stores.")
        instance.delete()


class StoreProductListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/stores/{store_id}/products/ — list products for a store
    POST /api/stores/{store_id}/products/ — add a product (vendor of that store only)
    """
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        return Product.objects.filter(store_id=self.kwargs['store_id'])

    def perform_create(self, serializer):
        store = Store.objects.get(pk=self.kwargs['store_id'])
        if store.vendor != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only add products to your own stores.")
        serializer.save(store=store)


# ── Products ──────────────────────────────────────────────────────────────────

class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    """GET/PUT/PATCH/DELETE /api/products/{product_id}/"""
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

    def get_permissions(self):
        if self.request.method in permissions.SAFE_METHODS:
            return [permissions.AllowAny()]
        return [permissions.IsAuthenticated()]

    def perform_update(self, serializer):
        if serializer.instance.store.vendor != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only edit products in your own stores.")
        serializer.save()

    def perform_destroy(self, instance):
        if instance.store.vendor != self.request.user:
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied("You can only delete products in your own stores.")
        instance.delete()


# ── Reviews ───────────────────────────────────────────────────────────────────

class ProductReviewListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/products/{product_id}/reviews/ — list reviews
    POST /api/products/{product_id}/reviews/ — leave a review (authenticated)
    """
    serializer_class = ReviewSerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def get_queryset(self):
        return Review.objects.filter(product_id=self.kwargs['product_id'])

    def perform_create(self, serializer):
        product_id = self.kwargs['product_id']
        purchased = OrderItem.objects.filter(
            order__buyer=self.request.user, product_id=product_id
        ).exists()
        serializer.save(
            buyer=self.request.user,
            product_id=product_id,
            verified=purchased,
        )
