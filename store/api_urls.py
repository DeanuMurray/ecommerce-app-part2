from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from . import api_views

urlpatterns = [
    # Auth tokens
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Vendors
    path('vendors/', api_views.VendorListView.as_view(), name='api-vendor-list'),
    path('vendors/<int:vendor_id>/stores/', api_views.VendorStoreListCreateView.as_view(), name='api-vendor-stores'),

    # Stores
    path('stores/<int:pk>/', api_views.StoreDetailView.as_view(), name='api-store-detail'),
    path('stores/<int:store_id>/products/', api_views.StoreProductListCreateView.as_view(), name='api-store-products'),

    # Products
    path('products/<int:pk>/', api_views.ProductDetailView.as_view(), name='api-product-detail'),
    path('products/<int:product_id>/reviews/', api_views.ProductReviewListCreateView.as_view(), name='api-product-reviews'),
]
