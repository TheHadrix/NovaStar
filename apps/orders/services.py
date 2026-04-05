from decimal import Decimal

from django.db import transaction
from django.db.models import F
from django.utils import timezone

from apps.catalog.models import Product

from .models import Coupon, Order, OrderItem, OrderStatusUpdate, PaymentAttempt


SHIPPING_FLAT_RATE = Decimal('12.00')


def get_valid_coupon(code):
    now = timezone.now()
    return Coupon.objects.filter(
        code__iexact=code,
        active=True,
        valid_from__lte=now,
        valid_to__gte=now,
        used_count__lt=F('usage_limit'),
    ).first()


def cart_snapshot(cart):
    product_ids = [int(product_id) for product_id in cart.cart.keys()]
    products = {product.id: product for product in Product.objects.filter(id__in=product_ids)}
    items = []
    subtotal = Decimal('0.00')
    for product_id, raw in cart.cart.items():
        product = products.get(int(product_id))
        if not product:
            continue
        quantity = int(raw['quantity'])
        unit_price = Decimal(raw['price'])
        line_total = unit_price * quantity
        items.append({'product': product, 'quantity': quantity, 'unit_price': unit_price, 'line_total': line_total})
        subtotal += line_total
    return items, subtotal


def totals_for_cart(cart, coupon=None):
    items, subtotal = cart_snapshot(cart)
    discount = coupon.calculate_discount(subtotal) if coupon else Decimal('0.00')
    shipping = SHIPPING_FLAT_RATE if items else Decimal('0.00')
    total = max(subtotal - discount, Decimal('0.00')) + shipping
    return {
        'items': items,
        'subtotal': subtotal,
        'discount': discount,
        'shipping': shipping,
        'total': total,
    }


def stringify_address(address):
    parts = [
        address.title,
        address.full_name,
        address.phone,
        address.line1,
        address.line2,
        f'{address.city}, {address.state} {address.postal_code}',
        address.country,
    ]
    return '\n'.join(part for part in parts if part)


@transaction.atomic
def create_order_from_cart(*, user, cart, address, notes, coupon=None, simulation='success'):
    totals = totals_for_cart(cart, coupon)
    order = Order.objects.create(
        user=user,
        shipping_address_snapshot=stringify_address(address),
        billing_address_snapshot=stringify_address(address),
        notes=notes,
        subtotal=totals['subtotal'],
        discount_amount=totals['discount'],
        shipping_cost=totals['shipping'],
        total_amount=totals['total'],
        coupon=coupon,
        payment_status='paid' if simulation == 'success' else 'failed',
        status='processing' if simulation == 'success' else 'pending',
    )
    for item in totals['items']:
        OrderItem.objects.create(
            order=order,
            product=item['product'],
            product_name=item['product'].name,
            unit_price=item['unit_price'],
            quantity=item['quantity'],
        )
        item['product'].inventory = max(item['product'].inventory - item['quantity'], 0)
        item['product'].save(update_fields=['inventory'])
    PaymentAttempt.objects.create(
        order=order,
        amount=totals['total'],
        status='success' if simulation == 'success' else 'failed',
        gateway_response='Mock gateway approved transaction.' if simulation == 'success' else 'Mock gateway rejected transaction.',
    )
    OrderStatusUpdate.objects.create(order=order, status=order.status, note='Order created from checkout flow.')
    if coupon:
        Coupon.objects.filter(pk=coupon.pk).update(used_count=F('used_count') + 1)
    cart.clear()
    return order, totals
