from django.test import TestCase, Client, override_settings
from django.contrib.auth import get_user_model
from .models import Product, Store, Order, OrderItem, Review
from django.urls import reverse
from decimal import Decimal

User = get_user_model()


class StoreModelTests(TestCase):
    """Tests for Store and Product models."""

    def setUp(self):
        self.vendor = User.objects.create_user(
            username='vendor', password='pass', is_vendor=True
        )
        self.store = Store.objects.create(vendor=self.vendor, name='My Store')
        self.product = Product.objects.create(
            store=self.store, name='Widget',
            price=Decimal('9.99'), stock=10,
        )

    def test_store_str(self):
        self.assertEqual(str(self.store), 'My Store')

    def test_product_str(self):
        self.assertEqual(str(self.product), 'Widget')

    def test_order_str(self):
        buyer = User.objects.create_user(username='buyer', password='pass')
        order = Order.objects.create(buyer=buyer, total=Decimal('9.99'))
        self.assertIn('Order #', str(order))
        self.assertIn('buyer', str(order))


class ProductListViewTests(TestCase):
    """Tests for the product list (home) page."""

    def setUp(self):
        vendor = User.objects.create_user(
            username='v', password='pass', is_vendor=True
        )
        store = Store.objects.create(vendor=vendor, name='Store')
        Product.objects.create(
            store=store, name='Visible Product',
            price=Decimal('5.00'), stock=3,
        )

    def test_product_list_returns_200(self):
        response = self.client.get(reverse('store:product_list'))
        self.assertEqual(response.status_code, 200)

    def test_product_list_shows_products(self):
        response = self.client.get(reverse('store:product_list'))
        self.assertContains(response, 'Visible Product')


class CartViewTests(TestCase):
    """Tests for cart functionality."""

    def setUp(self):
        vendor = User.objects.create_user(
            username='v', password='pass', is_vendor=True
        )
        store = Store.objects.create(vendor=vendor, name='Store')
        self.product = Product.objects.create(
            store=store, name='Item', price=Decimal('3.00'), stock=5
        )

    def test_cart_view_loads(self):
        response = self.client.get(reverse('store:cart'))
        self.assertEqual(response.status_code, 200)

    def test_add_to_cart_redirects(self):
        response = self.client.post(
            reverse('store:add_to_cart', args=[self.product.pk])
        )
        self.assertRedirects(response, reverse('store:cart'))

    def test_add_to_cart_increments_session(self):
        self.client.post(
            reverse('store:add_to_cart', args=[self.product.pk])
        )
        self.client.post(
            reverse('store:add_to_cart', args=[self.product.pk])
        )
        session = self.client.session
        self.assertEqual(
            session['cart'].get(str(self.product.pk)), 2
        )


class VendorAccessTests(TestCase):
    """Tests for vendor-only view restrictions."""

    def setUp(self):
        self.buyer = User.objects.create_user(
            username='buyer', password='pass', is_vendor=False
        )
        self.vendor = User.objects.create_user(
            username='vendor', password='pass', is_vendor=True
        )

    def test_vendor_stores_requires_login(self):
        response = self.client.get(reverse('store:vendor_stores'))
        self.assertNotEqual(response.status_code, 200)

    def test_buyer_cannot_access_vendor_stores(self):
        self.client.login(username='buyer', password='pass')
        response = self.client.get(reverse('store:vendor_stores'))
        self.assertEqual(response.status_code, 403)

    def test_vendor_can_access_vendor_stores(self):
        self.client.login(username='vendor', password='pass')
        response = self.client.get(reverse('store:vendor_stores'))
        self.assertEqual(response.status_code, 200)


class ReviewTests(TestCase):
    """Tests for review verification logic."""

    def setUp(self):
        self.vendor = User.objects.create_user(
            username='vendor', password='pass', is_vendor=True
        )
        self.buyer = User.objects.create_user(
            username='buyer', password='pass', email='buyer@example.com'
        )
        self.store = Store.objects.create(
            vendor=self.vendor, name='Vendor Store'
        )
        self.product = Product.objects.create(
            store=self.store, name='Prod',
            price=Decimal('10.00'), stock=5,
        )

    def test_review_verified_if_purchased(self):
        order = Order.objects.create(
            buyer=self.buyer, total=Decimal('10.00')
        )
        OrderItem.objects.create(
            order=order,
            product_name=self.product.name,
            product_id=self.product.pk,
            price=self.product.price,
            quantity=1,
        )
        self.client.login(username='buyer', password='pass')
        self.client.post(
            reverse('store:add_review', args=(self.product.pk,)),
            {'rating': 5, 'content': 'Great'},
        )
        self.assertEqual(Review.objects.count(), 1)
        self.assertTrue(Review.objects.first().verified)

    def test_review_unverified_if_not_purchased(self):
        self.client.login(username='buyer', password='pass')
        self.client.post(
            reverse('store:add_review', args=(self.product.pk,)),
            {'rating': 3, 'content': 'OK'},
        )
        self.assertEqual(Review.objects.count(), 1)
        self.assertFalse(Review.objects.first().verified)


class CheckoutTests(TestCase):
    """Tests for checkout: order creation, stock reduction, email."""

    def setUp(self):
        self.vendor = User.objects.create_user(
            username='vendor', password='pass', is_vendor=True
        )
        self.buyer = User.objects.create_user(
            username='buyer', password='pass', email='buyer@example.com'
        )
        self.store = Store.objects.create(
            vendor=self.vendor, name='Vendor Store'
        )
        self.product = Product.objects.create(
            store=self.store, name='Prod',
            price=Decimal('10.00'), stock=5,
        )

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
    )
    def test_checkout_creates_order_and_sends_email(self):
        self.client.login(username='buyer', password='pass')
        session = self.client.session
        session['cart'] = {str(self.product.pk): 2}
        session.save()
        self.client.post(reverse('store:checkout'))
        self.assertEqual(Order.objects.count(), 1)
        order = Order.objects.first()
        self.assertEqual(order.total, Decimal('20.00'))
        self.assertEqual(
            Product.objects.get(pk=self.product.pk).stock, 3
        )
        from django.core.mail import outbox
        self.assertEqual(len(outbox), 1)
        self.assertIn('Invoice for Order', outbox[0].subject)

    @override_settings(
        EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend'
    )
    def test_checkout_clears_cart(self):
        self.client.login(username='buyer', password='pass')
        session = self.client.session
        session['cart'] = {str(self.product.pk): 1}
        session.save()
        self.client.post(reverse('store:checkout'))
        self.assertEqual(self.client.session.get('cart'), {})

    def test_empty_cart_redirects_home(self):
        self.client.login(username='buyer', password='pass')
        response = self.client.post(reverse('store:checkout'))
        self.assertRedirects(response, reverse('store:product_list'))

