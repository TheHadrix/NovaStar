from django.contrib.auth.views import PasswordChangeView, PasswordChangeDoneView
from django.urls import path

from .views import (
    AccountLoginView,
    AccountLogoutView,
    SignUpView,
    address_delete,
    address_list,
    dashboard,
    order_detail,
    order_history,
    profile,
    support_center,
    toggle_wishlist,
    wishlist,
)

urlpatterns = [
    path('login/', AccountLoginView.as_view(), name='login'),
    path('logout/', AccountLogoutView.as_view(), name='logout'),
    path('signup/', SignUpView.as_view(), name='signup'),
    path('dashboard/', dashboard, name='account-dashboard'),
    path('profile/', profile, name='account-profile'),
    path('password/', PasswordChangeView.as_view(template_name='accounts/password_change.html', success_url='/account/password/done/'), name='password_change'),
    path('password/done/', PasswordChangeDoneView.as_view(template_name='accounts/password_change_done.html'), name='password_change_done'),
    path('addresses/', address_list, name='account-addresses'),
    path('addresses/<int:pk>/delete/', address_delete, name='account-address-delete'),
    path('wishlist/', wishlist, name='wishlist'),
    path('wishlist/toggle/<int:product_id>/', toggle_wishlist, name='wishlist-toggle'),
    path('orders/', order_history, name='account-orders'),
    path('orders/<str:order_number>/', order_detail, name='account-order-detail'),
    path('support/', support_center, name='account-support'),
]
