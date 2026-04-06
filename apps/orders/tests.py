from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.accounts.models import Address
from apps.catalog.models import Category, Product, ProductReview
from apps.orders.models import Coupon, Order

User = get_user_model()


class CheckoutWorkflowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username='buyer', password='secret123', phone='1234567890')
        self.address = Address.objects.create(
            user=self.user,
            title='Home',
            full_name='Buyer Demo',
            phone='1234567890',
            line1='123 Main St',
            city='Austin',
            state='TX',
            postal_code='73301',
            country='United States',
            is_default=True,
        )
        self.category = Category.objects.create(name='Gear', slug='gear')
        self.product = Product.objects.create(
            name='Field Pack',
            slug='field-pack',
            sku='FIELD-1',
            category=self.category,
            short_description='Ready for travel',
            description='A dependable bag.',
            price=Decimal('50.00'),
            inventory=25,
        )
        self.coupon = Coupon.objects.create(
            code='SAVE10',
            discount_type='percent',
            value=Decimal('10.00'),
            active=True,
            valid_from=timezone.now() - timedelta(days=1),
            valid_to=timezone.now() + timedelta(days=5),
            usage_limit=10,
        )

    def _seed_cart(self):
        session = self.client.session
        session['cart'] = {str(self.product.id): {'quantity': 2, 'price': str(self.product.price)}}
        session.save()

    def test_coupon_and_checkout_flow_creates_paid_order(self):
        self.client.force_login(self.user)
        self._seed_cart()

        response = self.client.post(reverse('apply-coupon'), {'code': 'SAVE10'})
        self.assertEqual(response.status_code, 302)

        response = self.client.post(reverse('checkout-address'), {'shipping_address': self.address.id, 'notes': 'Leave at front desk'})
        self.assertRedirects(response, reverse('checkout-payment'))

        response = self.client.post(reverse('checkout-payment'), {'payment_method': 'card', 'simulation': 'success'})
        self.assertRedirects(response, reverse('checkout-review'))

        response = self.client.post(reverse('checkout-review'))
        order = Order.objects.get(user=self.user)
        self.assertRedirects(response, reverse('order-success', kwargs={'order_number': order.order_number}))
        self.assertEqual(order.payment_status, 'paid')
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.total_amount, Decimal('102.00'))

    def test_cart_quantity_can_update_with_htmx(self):
        self.client.force_login(self.user)
        self._seed_cart()

        response = self.client.post(
            reverse('cart-update', args=[self.product.id]),
            {'quantity': 3},
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Start checkout')
        self.assertContains(response, '$150.00')

    def test_paid_customer_can_submit_review(self):
        self.client.force_login(self.user)
        order = Order.objects.create(
            user=self.user,
            shipping_address_snapshot='123 Main St',
            billing_address_snapshot='123 Main St',
            status='delivered',
            payment_status='paid',
            subtotal=Decimal('50.00'),
            total_amount=Decimal('62.00'),
            shipping_cost=Decimal('12.00'),
        )
        order.items.create(product=self.product, product_name=self.product.name, unit_price=self.product.price, quantity=1)

        response = self.client.post(reverse('product-detail', args=[self.product.slug]), {
            'review-rating': 5,
            'review-title': 'Excellent',
            'review-comment': 'Loved it',
            'submit_review': '1',
        })

        self.assertEqual(response.status_code, 302)
        review = ProductReview.objects.get(user=self.user, product=self.product)
        self.assertFalse(review.is_approved)
        self.assertEqual(review.title, 'Excellent')
