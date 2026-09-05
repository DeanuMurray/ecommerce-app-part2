from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Store, Product, Review

User = get_user_model()


class VendorSerializer(serializers.ModelSerializer):
    store_count = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'store_count']

    def get_store_count(self, obj):
        return obj.store_set.count()


class StoreSerializer(serializers.ModelSerializer):
    vendor_username = serializers.ReadOnlyField(source='vendor.username')

    class Meta:
        model = Store
        fields = ['id', 'vendor', 'vendor_username', 'name', 'description', 'logo', 'created_at']
        read_only_fields = ['vendor', 'created_at']


class ProductSerializer(serializers.ModelSerializer):
    store_name = serializers.ReadOnlyField(source='store.name')

    class Meta:
        model = Product
        fields = ['id', 'store', 'store_name', 'name', 'description', 'price', 'stock', 'image', 'created_at']
        read_only_fields = ['store', 'created_at']


class ReviewSerializer(serializers.ModelSerializer):
    buyer_username = serializers.ReadOnlyField(source='buyer.username')

    class Meta:
        model = Review
        fields = ['id', 'product', 'buyer', 'buyer_username', 'rating', 'content', 'verified', 'created_at']
        read_only_fields = ['product', 'buyer', 'verified', 'created_at']
