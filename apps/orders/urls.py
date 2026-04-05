from django.urls import path

from .views import (
    apply_coupon,
    cart_add,
    cart_detail,
    cart_remove,
    cart_update,
    checkout_address,
    checkout_payment,
    checkout_review,
    order_success,
    order_tracking_partial,
)

urlpatterns = [
    path('cart/', cart_detail, name='cart-detail'),
    path('cart/add/<int:product_id>/', cart_add, name='cart-add'),
    path('cart/update/<int:product_id>/', cart_update, name='cart-update'),
    path('cart/remove/<int:product_id>/', cart_remove, name='cart-remove'),
    path('coupon/apply/', apply_coupon, name='apply-coupon'),
    path('checkout/address/', checkout_address, name='checkout-address'),
    path('checkout/payment/', checkout_payment, name='checkout-payment'),
    path('checkout/review/', checkout_review, name='checkout-review'),
    path('success/<str:order_number>/', order_success, name='order-success'),
    path('track/<str:order_number>/', order_tracking_partial, name='order-tracking-partial'),
]
