from datetime import timedelta
from decimal import Decimal
import random

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.accounts.models import Address
from apps.catalog.models import Category, Product, ProductReview
from apps.orders.models import Coupon, Order, OrderItem, OrderStatusUpdate, PaymentAttempt
from apps.supportdesk.models import SupportTicket, TicketReply

User = get_user_model()


class Command(BaseCommand):
    help = 'Seed the project with demo commerce data.'

    def handle(self, *args, **options):
        staff, _ = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'first_name': 'Northstar',
                'last_name': 'Admin',
                'is_staff': True,
                'is_superuser': True,
            },
        )
        if not staff.check_password('admin12345'):
            staff.set_password('admin12345')
            staff.save()

        customers = []
        for idx in range(1, 6):
            user, _ = User.objects.get_or_create(
                username=f'customer{idx}',
                defaults={
                    'email': f'customer{idx}@example.com',
                    'first_name': f'Customer{idx}',
                    'last_name': 'Demo',
                },
            )
            user.set_password('demo12345')
            user.save()
            Address.objects.get_or_create(
                user=user,
                title='Primary',
                defaults={
                    'full_name': f'{user.first_name} {user.last_name}',
                    'phone': '555-0100',
                    'line1': f'{100 + idx} Market Street',
                    'city': 'Seattle',
                    'state': 'WA',
                    'postal_code': f'9810{idx}',
                    'country': 'United States',
                    'is_default': True,
                },
            )
            customers.append(user)

        gear, _ = Category.objects.get_or_create(name='Gear', slug='gear')
        audio, _ = Category.objects.get_or_create(name='Audio', slug='audio')
        office, _ = Category.objects.get_or_create(name='Office', slug='office')

        products = []
        catalog = [
            ('Aurora Headphones', audio, Decimal('149.00'), ['audio', 'featured']),
            ('Atlas Backpack', gear, Decimal('129.00'), ['travel', 'gear']),
            ('Summit Bottle', gear, Decimal('34.00'), ['outdoor', 'eco']),
            ('Column Desk Lamp', office, Decimal('89.00'), ['office', 'lighting']),
            ('Tactile Keyboard', office, Decimal('119.00'), ['office', 'tech']),
            ('Voyage Sling', gear, Decimal('74.00'), ['travel', 'daily']),
        ]
        for idx, (name, category, price, tags) in enumerate(catalog, start=1):
            product, _ = Product.objects.get_or_create(
                sku=f'SKU-{idx:03d}',
                defaults={
                    'name': name,
                    'slug': name.lower().replace(' ', '-'),
                    'category': category,
                    'short_description': f'{name} short description',
                    'description': f'{name} is a polished demo product for the Northstar storefront.',
                    'price': price,
                    'compare_at_price': price + Decimal('20.00'),
                    'inventory': 20 + idx * 3,
                    'featured': idx <= 3,
                    'status': 'active',
                },
            )
            product.tags.set(tags)
            products.append(product)

        coupon, _ = Coupon.objects.get_or_create(
            code='WELCOME10',
            defaults={
                'description': 'Welcome discount',
                'discount_type': 'percent',
                'value': Decimal('10.00'),
                'active': True,
                'valid_from': timezone.now() - timedelta(days=7),
                'valid_to': timezone.now() + timedelta(days=90),
                'usage_limit': 100,
            },
        )

        status_options = ['processing', 'shipped', 'delivered']
        for idx, user in enumerate(customers, start=1):
            address = user.addresses.first()
            order, created = Order.objects.get_or_create(
                user=user,
                order_number=f'DEMOORDER{idx:03d}',
                defaults={
                    'shipping_address_snapshot': str(address),
                    'billing_address_snapshot': str(address),
                    'status': random.choice(status_options),
                    'payment_status': 'paid',
                    'subtotal': Decimal('0.00'),
                    'discount_amount': Decimal('10.00') if idx % 2 == 0 else Decimal('0.00'),
                    'shipping_cost': Decimal('12.00'),
                    'total_amount': Decimal('0.00'),
                    'coupon': coupon if idx % 2 == 0 else None,
                },
            )
            if created:
                subtotal = Decimal('0.00')
                selected = random.sample(products, 2)
                for product in selected:
                    qty = random.randint(1, 2)
                    OrderItem.objects.create(
                        order=order,
                        product=product,
                        product_name=product.name,
                        unit_price=product.price,
                        quantity=qty,
                    )
                    subtotal += product.price * qty
                order.subtotal = subtotal
                order.total_amount = subtotal - order.discount_amount + order.shipping_cost
                order.save(update_fields=['subtotal', 'total_amount'])
                PaymentAttempt.objects.create(
                    order=order,
                    amount=order.total_amount,
                    status='success',
                    gateway_response='Seeded successful payment.',
                )
                OrderStatusUpdate.objects.create(order=order, status='processing', note='Order received.')
                OrderStatusUpdate.objects.create(order=order, status=order.status, note='Seeded status update.')

        for idx, product in enumerate(products[:4], start=1):
            ProductReview.objects.get_or_create(
                user=customers[idx - 1],
                product=product,
                defaults={
                    'rating': random.randint(4, 5),
                    'title': f'Great pick #{idx}',
                    'comment': 'Really happy with the quality and finish of this item.',
                    'is_approved': True,
                },
            )

        for idx, user in enumerate(customers[:3], start=1):
            ticket, _ = SupportTicket.objects.get_or_create(
                user=user,
                subject=f'Shipping question #{idx}',
                defaults={
                    'message': 'Can you confirm when my order will arrive?',
                    'status': 'in_progress' if idx == 1 else 'open',
                    'priority': 'medium',
                    'assigned_to': staff,
                },
            )
            TicketReply.objects.get_or_create(
                ticket=ticket,
                author=staff,
                message='We are reviewing the shipment and will update you shortly.',
            )

        self.stdout.write(self.style.SUCCESS('Demo store data created.'))
        self.stdout.write('Admin login: admin / admin12345')
        self.stdout.write('Customer login: customer1 / demo12345')
