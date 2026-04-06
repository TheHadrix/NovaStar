from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.catalog.models import Category, Product, ProductReview

User = get_user_model()


class AdminPanelWorkflowTests(TestCase):
    def setUp(self):
        self.staff = User.objects.create_user(username='manager', password='secret123', is_staff=True)
        self.customer = User.objects.create_user(username='customer', password='secret123')
        self.category = Category.objects.create(name='Audio', slug='audio')
        self.product = Product.objects.create(
            name='Studio Headphones',
            slug='studio-headphones',
            sku='AUDIO-1',
            category=self.category,
            short_description='Focus-ready sound',
            description='Rich sound profile.',
            price=Decimal('120.00'),
            inventory=10,
        )
        self.review = ProductReview.objects.create(
            user=self.customer,
            product=self.product,
            rating=4,
            title='Good tone',
            comment='Very solid.',
            is_approved=False,
        )
        self.client.force_login(self.staff)

    def test_admin_can_create_product_without_slug(self):
        response = self.client.post(reverse('admin-products'), {
            'name': 'Transit Speaker',
            'sku': 'AUDIO-2',
            'category': self.category.id,
            'short_description': 'Portable sound',
            'description': 'Compact and durable.',
            'price': '89.00',
            'compare_at_price': '99.00',
            'inventory': 7,
            'status': 'active',
            'featured': 'on',
            'tag_names': 'portable, speaker',
        })

        self.assertEqual(response.status_code, 302)
        product = Product.objects.get(sku='AUDIO-2')
        self.assertEqual(product.slug, 'transit-speaker')

    def test_admin_can_toggle_review_with_htmx(self):
        response = self.client.post(reverse('admin-review-toggle', args=[self.review.pk]), HTTP_HX_REQUEST='true')

        self.assertEqual(response.status_code, 200)
        self.review.refresh_from_db()
        self.assertTrue(self.review.is_approved)
        self.assertContains(response, 'approved')

    def test_admin_dashboard_renders_chart_json(self):
        response = self.client.get(reverse('admin-dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'sales-chart-data')
        self.assertContains(response, 'traffic-chart-data')
