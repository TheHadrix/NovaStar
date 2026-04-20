from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout
from django.contrib.auth.views import LoginView, LogoutView
from django.db.models import Count, Sum
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils.decorators import method_decorator
from django.views.generic import CreateView
from django_ratelimit.decorators import ratelimit

from apps.catalog.models import Product
from apps.orders.models import Order
from apps.supportdesk.models import SupportTicket

from .forms import AddressForm, LoginForm, ProfileForm, SignUpForm
from .models import Address, WishlistItem


@method_decorator(ratelimit(key='ip', rate='5/m', method='POST', block=True), name='dispatch')
class AccountLoginView(LoginView):
    template_name = 'registration/login.html'
    authentication_form = LoginForm

    def get_success_url(self):
        if self.request.user.is_staff:
            return reverse_lazy('admin-dashboard')
        return super().get_success_url()


def account_logout(request):
    logout(request)
    messages.success(request, 'شما از حساب کاربری خارج شدید.')
    return redirect('home')


@method_decorator(ratelimit(key='ip', rate='3/m', method='POST', block=True), name='dispatch')
class SignUpView(CreateView):
    form_class = SignUpForm
    template_name = 'registration/signup.html'
    success_url = reverse_lazy('login')


@login_required
def dashboard(request):
    orders = request.user.orders.order_by('-created_at')[:5]
    stats = request.user.orders.aggregate(total_orders=Count('id'), total_spent=Sum('total_amount'))
    context = {
        'orders': orders,
        'stats': stats,
        'wishlist_count': request.user.wishlist_items.count(),
        'ticket_count': request.user.support_tickets.count(),
    }
    return render(request, 'accounts/dashboard.html', context)


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'پروفایل شما به‌روزرسانی شد.')
        return redirect('account-profile')
    return render(request, 'accounts/profile.html', {'form': form})


@login_required
def address_list(request):
    form = AddressForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        address = form.save(commit=False)
        address.user = request.user
        if address.is_default:
            request.user.addresses.update(is_default=False)
        address.save()
        messages.success(request, 'آدرس با موفقیت ذخیره شد.')
        return redirect('account-addresses')
    return render(request, 'accounts/addresses.html', {'form': form, 'addresses': request.user.addresses.all()})


@login_required
def address_delete(request, pk):
    address = get_object_or_404(Address, pk=pk, user=request.user)
    address.delete()
    messages.success(request, 'آدرس حذف شد.')
    return redirect('account-addresses')


@login_required
def wishlist(request):
    items = request.user.wishlist_items.select_related('product')
    return render(request, 'accounts/wishlist.html', {
        'items': items,
        'wishlisted_product_ids': list(items.values_list('product_id', flat=True)),
    })


@login_required
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, pk=product_id)
    item, created = WishlistItem.objects.get_or_create(user=request.user, product_id=product_id)
    is_wishlisted = created
    if not created:
        item.delete()
        if not getattr(request, 'htmx', False):
            messages.info(request, 'محصول از علاقه‌مندی‌ها حذف شد.')
        is_wishlisted = False
    else:
        if not getattr(request, 'htmx', False):
            messages.success(request, 'محصول به علاقه‌مندی‌ها اضافه شد.')
    if getattr(request, 'htmx', False):
        variant = request.GET.get('variant') or request.POST.get('variant') or 'card'
        return render(request, 'includes/wishlist_button.html', {
            'product': product,
            'is_wishlisted': is_wishlisted,
            'variant': variant,
        })
    return redirect(request.META.get('HTTP_REFERER', 'wishlist'))


@login_required
def order_history(request):
    orders = request.user.orders.prefetch_related('items__product').order_by('-created_at')
    return render(request, 'accounts/order_history.html', {'orders': orders})


@login_required
def order_detail(request, order_number):
    order = get_object_or_404(Order.objects.prefetch_related('items__product', 'status_updates'), order_number=order_number, user=request.user)
    return render(request, 'accounts/order_detail.html', {'order': order})


@login_required
def support_center(request):
    tickets = SupportTicket.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'accounts/support_center.html', {'tickets': tickets})
