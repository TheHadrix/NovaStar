from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from django_ratelimit.decorators import ratelimit

from apps.catalog.models import Product

from .cart import Cart
from .forms import CartUpdateForm, CheckoutAddressForm, CouponApplyForm, PaymentSimulationForm
from .models import Coupon, Order
from .services import create_order_from_cart, get_valid_coupon, totals_for_cart


def _cart_context(request):
    cart = Cart(request)
    return {'cart': cart, 'coupon_form': CouponApplyForm()}


def _render_cart_response(request):
    template = 'orders/partials/cart_content.html' if getattr(request, 'htmx', False) else 'orders/cart.html'
    return render(request, template, _cart_context(request))


def cart_detail(request):
    return _render_cart_response(request)


@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id, status='active')
    form = CartUpdateForm(request.POST)
    if form.is_valid():
        cart.add(product, quantity=form.cleaned_data['quantity'])
        messages.success(request, 'سبد خرید به‌روزرسانی شد.')
    return _render_cart_response(request) if getattr(request, 'htmx', False) else redirect('cart-detail')


@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id)
    form = CartUpdateForm(request.POST)
    if form.is_valid():
        cart.add(product, quantity=form.cleaned_data['quantity'], override=True)
        # messages.success(request, 'تعداد محصول به‌روزرسانی شد.')
    return _render_cart_response(request) if getattr(request, 'htmx', False) else redirect('cart-detail')


@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, pk=product_id)
    cart.remove(product)
    messages.info(request, 'محصول از سبد خرید حذف شد.')
    return _render_cart_response(request) if getattr(request, 'htmx', False) else redirect('cart-detail')


@require_POST
@ratelimit(key='ip', rate='10/m', method='POST', block=True)
def apply_coupon(request):
    form = CouponApplyForm(request.POST)
    if form.is_valid():
        coupon = get_valid_coupon(form.cleaned_data['code'])
        if coupon:
            request.session['coupon_id'] = coupon.id
            messages.success(request, f'کد تخفیف {coupon.code} اعمال شد.')
        else:
            request.session.pop('coupon_id', None)
            messages.error(request, 'کد تخفیف نامعتبر است یا تاریخ آن گذشته است.')
    return redirect('checkout-address')


def _session_coupon(request):
    coupon_id = request.session.get('coupon_id')
    if not coupon_id:
        return None
    return Coupon.objects.filter(pk=coupon_id).first()


@login_required
def checkout_address(request):
    cart = Cart(request)
    if len(cart) == 0:
        messages.info(request, 'سبد خرید شما خالی است.')
        return redirect('product-list')
    form = CheckoutAddressForm(request.POST or None, user=request.user)
    if request.method == 'POST' and form.is_valid():
        request.session[settings.CHECKOUT_SESSION_ID] = {
            'address_id': form.cleaned_data['shipping_address'].id,
            'notes': form.cleaned_data['notes'],
        }
        return redirect('checkout-payment')
    totals = totals_for_cart(cart, _session_coupon(request))
    return render(request, 'orders/checkout_address.html', {'form': form, 'totals': totals, 'coupon_form': CouponApplyForm()})


@login_required
def checkout_payment(request):
    cart = Cart(request)
    checkout_data = request.session.get(settings.CHECKOUT_SESSION_ID)
    if not checkout_data:
        return redirect('checkout-address')
    form = PaymentSimulationForm(request.POST or None)
    totals = totals_for_cart(cart, _session_coupon(request))
    if request.method == 'POST' and form.is_valid():
        checkout_data['payment_method'] = form.cleaned_data['payment_method']
        checkout_data['simulation'] = form.cleaned_data['simulation']
        request.session[settings.CHECKOUT_SESSION_ID] = checkout_data
        return redirect('checkout-review')
    return render(request, 'orders/checkout_payment.html', {'form': form, 'totals': totals})


@login_required
def checkout_review(request):
    cart = Cart(request)
    checkout_data = request.session.get(settings.CHECKOUT_SESSION_ID)
    if not checkout_data or 'simulation' not in checkout_data:
        return redirect('checkout-payment')
    address = request.user.addresses.filter(pk=checkout_data['address_id']).first()
    if not address:
        messages.error(request, 'آدرس انتخاب‌شده پیدا نشد.')
        return redirect('checkout-address')
    coupon = _session_coupon(request)
    totals = totals_for_cart(cart, coupon)
    if request.method == 'POST':
        order, _ = create_order_from_cart(
            user=request.user,
            cart=cart,
            address=address,
            notes=checkout_data.get('notes', ''),
            coupon=coupon,
            simulation=checkout_data.get('simulation', 'success'),
        )
        request.session.pop(settings.CHECKOUT_SESSION_ID, None)
        request.session.pop('coupon_id', None)
        if order.payment_status == 'paid':
            messages.success(request, 'سفارش شما با موفقیت ثبت شد.')
        else:
            messages.warning(request, 'سفارش ثبت شد، اما پرداخت در درگاه آزمایشی ناموفق بود.')
        return redirect('order-success', order_number=order.order_number)
    return render(request, 'orders/checkout_review.html', {'address': address, 'totals': totals, 'coupon': coupon, 'checkout_data': checkout_data})


@login_required
def order_success(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related('status_updates'), order_number=order_number, user=request.user)
    return render(request, 'orders/order_success.html', {'order': order})


@login_required
def order_tracking_partial(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related('status_updates'), order_number=order_number, user=request.user)
    return render(request, 'orders/partials/status_timeline.html', {'order': order})
