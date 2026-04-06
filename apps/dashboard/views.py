import json
from datetime import timedelta

from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from taggit.models import Tag

from apps.catalog.models import Category, Product, ProductImage, ProductReview
from apps.orders.models import Coupon, Order, OrderStatusUpdate
from apps.supportdesk.models import SupportTicket, TicketReply

from .forms import (
    CategoryAdminForm,
    CouponAdminForm,
    CustomerAdminForm,
    OrderAdminForm,
    ProductAdminForm,
    SupportTicketAdminForm,
    TicketReplyAdminForm,
)

User = get_user_model()


def _admin_base_context(period='30'):
    days = {'7': 7, '30': 30, '365': 365}.get(period, 30)
    start_date = timezone.now() - timedelta(days=days)
    paid_orders = Order.objects.filter(created_at__gte=start_date, payment_status='paid')
    sales_series = list(
        paid_orders.annotate(month=TruncMonth('created_at')).values('month').annotate(total=Sum('total_amount')).order_by('month')
    )
    traffic_series = [
        {'label': 'Homepage', 'visits': 1540},
        {'label': 'Catalog', 'visits': 1220},
        {'label': 'Checkout', 'visits': 410},
        {'label': 'Support', 'visits': 175},
    ]
    return {
        'period': period,
        'metrics': {
            'revenue': paid_orders.aggregate(value=Sum('total_amount'))['value'] or 0,
            'orders': paid_orders.count(),
            'customers': paid_orders.values('user').distinct().count(),
            'tickets_open': SupportTicket.objects.exclude(status__in=['resolved', 'closed']).count(),
            'reviews_pending': ProductReview.objects.filter(is_approved=False).count(),
        },
        'sales_series': sales_series,
        'traffic_series': traffic_series,
        'sales_chart_data': json.dumps({
            'labels': [point['month'].strftime('%b %Y') for point in sales_series if point['month']],
            'values': [float(point['total'] or 0) for point in sales_series],
        }),
        'traffic_chart_data': json.dumps({
            'labels': [point['label'] for point in traffic_series],
            'values': [point['visits'] for point in traffic_series],
        }),
    }


def _panel_context(page_title, page_kicker, period='30', **extra):
    context = _admin_base_context(period)
    context.update({'page_title': page_title, 'page_kicker': page_kicker})
    context.update(extra)
    return context


def _render_admin(request, template_name, page_title, page_kicker, **extra):
    return render(request, template_name, _panel_context(page_title, page_kicker, request.GET.get('period', '30'), **extra))


@staff_member_required(login_url='login')
def admin_dashboard(request):
    return _render_admin(
        request,
        'dashboard/admin_dashboard.html',
        'Overview',
        'Operations',
        best_sellers=Product.objects.annotate(quantity_sold=Sum('order_items__quantity')).order_by('-quantity_sold')[:6],
        recent_orders=Order.objects.select_related('user')[:8],
        support_tickets=SupportTicket.objects.select_related('user')[:6],
    )


@staff_member_required(login_url='login')
def admin_products(request):
    form = ProductAdminForm(request.POST or None, request.FILES or None, request=request)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Product created.')
        return redirect('admin-products')
    return _render_admin(
        request,
        'dashboard/products.html',
        'Products',
        'Catalog management',
        products=Product.objects.select_related('category').prefetch_related('tags', 'gallery_images').order_by('-created_at'),
        form=form,
    )


@staff_member_required(login_url='login')
def admin_product_edit(request, pk):
    product = get_object_or_404(Product.objects.prefetch_related('gallery_images', 'tags'), pk=pk)
    form = ProductAdminForm(request.POST or None, request.FILES or None, instance=product, request=request)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Product updated.')
        return redirect('admin-products')
    return _render_admin(
        request,
        'dashboard/entity_form.html',
        'Edit product',
        'Catalog management',
        form=form,
        object_label=product.name,
        gallery_images=product.gallery_images.all(),
    )


@staff_member_required(login_url='login')
def admin_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
        if getattr(request, 'htmx', False):
            return HttpResponse('')
        messages.success(request, 'Product deleted.')
        return redirect('admin-products')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'Delete product', 'Catalog management', object_label=product.name)


@staff_member_required(login_url='login')
def admin_categories(request):
    form = CategoryAdminForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Category saved.')
        return redirect('admin-categories')
    return _render_admin(
        request,
        'dashboard/categories.html',
        'Categories & tags',
        'Taxonomy',
        categories=Category.objects.select_related('parent').all(),
        tag_cloud=Tag.objects.annotate(product_count=Count('taggit_taggeditem_items')).order_by('-product_count', 'name')[:25],
        form=form,
    )


@staff_member_required(login_url='login')
def admin_category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    form = CategoryAdminForm(request.POST or None, instance=category)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Category updated.')
        return redirect('admin-categories')
    return _render_admin(request, 'dashboard/entity_form.html', 'Edit category', 'Taxonomy', form=form, object_label=category.name)


@staff_member_required(login_url='login')
def admin_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        if getattr(request, 'htmx', False):
            return HttpResponse('')
        messages.success(request, 'Category deleted.')
        return redirect('admin-categories')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'Delete category', 'Taxonomy', object_label=category.name)


@staff_member_required(login_url='login')
def admin_orders(request):
    return _render_admin(
        request,
        'dashboard/orders.html',
        'Orders',
        'Fulfillment desk',
        orders=Order.objects.select_related('user', 'coupon').prefetch_related('items', 'status_updates').order_by('-created_at'),
    )


@staff_member_required(login_url='login')
def admin_order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('user', 'coupon').prefetch_related('items', 'status_updates', 'payment_attempts'), pk=pk)
    form = OrderAdminForm(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid():
        previous_status = order.status
        order = form.save()
        note = form.cleaned_data.get('status_note') or 'Order updated from admin panel.'
        if previous_status != order.status or note:
            OrderStatusUpdate.objects.create(order=order, status=order.status, note=note)
        if request.POST.get('action') == 'refund':
            order.status = 'refunded'
            order.payment_status = 'refunded'
            order.save(update_fields=['status', 'payment_status', 'updated_at'])
            OrderStatusUpdate.objects.create(order=order, status='refunded', note='Refund issued from admin panel.')
            messages.success(request, 'Refund marked successfully.')
        else:
            messages.success(request, 'Order updated.')
        return redirect('admin-order-detail', pk=order.pk)
    return _render_admin(request, 'dashboard/order_detail.html', f'Order {order.order_number}', 'Fulfillment desk', order=order, form=form)


@staff_member_required(login_url='login')
def admin_customers(request):
    return _render_admin(
        request,
        'dashboard/customers.html',
        'Customers',
        'CRM',
        customers=User.objects.annotate(order_count=Count('orders')).order_by('-date_joined'),
    )


@staff_member_required(login_url='login')
def admin_customer_edit(request, pk):
    customer = get_object_or_404(User, pk=pk)
    form = CustomerAdminForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Customer profile updated.')
        return redirect('admin-customers')
    return _render_admin(request, 'dashboard/entity_form.html', 'Edit customer', 'CRM', form=form, object_label=str(customer))


@staff_member_required(login_url='login')
def admin_customer_delete(request, pk):
    customer = get_object_or_404(User, pk=pk)
    if request.user == customer:
        messages.error(request, 'You cannot delete your own account from this panel.')
        return redirect('admin-customers')
    if request.method == 'POST':
        customer.delete()
        messages.success(request, 'Customer deleted.')
        return redirect('admin-customers')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'Delete customer', 'CRM', object_label=str(customer))


@staff_member_required(login_url='login')
def admin_coupons(request):
    form = CouponAdminForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Coupon saved.')
        return redirect('admin-coupons')
    return _render_admin(
        request,
        'dashboard/coupons.html',
        'Discount codes',
        'Promotions',
        coupons=Coupon.objects.order_by('-valid_to'),
        form=form,
    )


@staff_member_required(login_url='login')
def admin_coupon_edit(request, pk):
    coupon = get_object_or_404(Coupon, pk=pk)
    form = CouponAdminForm(request.POST or None, instance=coupon)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Coupon updated.')
        return redirect('admin-coupons')
    return _render_admin(request, 'dashboard/entity_form.html', 'Edit coupon', 'Promotions', form=form, object_label=coupon.code)


@staff_member_required(login_url='login')
def admin_coupon_delete(request, pk):
    coupon = get_object_or_404(Coupon, pk=pk)
    if request.method == 'POST':
        coupon.delete()
        messages.success(request, 'Coupon deleted.')
        return redirect('admin-coupons')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'Delete coupon', 'Promotions', object_label=coupon.code)


@staff_member_required(login_url='login')
def admin_reviews(request):
    return _render_admin(
        request,
        'dashboard/reviews.html',
        'Reviews',
        'Moderation queue',
        reviews=ProductReview.objects.select_related('product', 'user').order_by('-created_at'),
    )


@staff_member_required(login_url='login')
def admin_review_toggle(request, pk):
    review = get_object_or_404(ProductReview.objects.select_related('product', 'user'), pk=pk)
    review.is_approved = not review.is_approved
    review.save(update_fields=['is_approved'])
    if getattr(request, 'htmx', False):
        return render(request, 'dashboard/partials/review_card.html', {'review': review})
    messages.success(request, 'Review moderation status updated.')
    return redirect('admin-reviews')


@staff_member_required(login_url='login')
def admin_review_delete(request, pk):
    review = get_object_or_404(ProductReview, pk=pk)
    review.delete()
    if getattr(request, 'htmx', False):
        return HttpResponse('')
    messages.success(request, 'Review deleted.')
    return redirect('admin-reviews')


@staff_member_required(login_url='login')
def admin_support(request):
    return _render_admin(
        request,
        'dashboard/support.html',
        'Support tickets',
        'Customer care',
        tickets=SupportTicket.objects.select_related('user', 'assigned_to').prefetch_related('replies').order_by('-created_at'),
    )


@staff_member_required(login_url='login')
def admin_ticket_detail(request, pk):
    ticket = get_object_or_404(SupportTicket.objects.select_related('user', 'assigned_to').prefetch_related('replies__author'), pk=pk)
    form = SupportTicketAdminForm(request.POST or None, instance=ticket, prefix='ticket')
    reply_form = TicketReplyAdminForm(request.POST or None, prefix='reply')
    if request.method == 'POST':
        if 'save_ticket' in request.POST and form.is_valid():
            form.save()
            messages.success(request, 'Ticket updated.')
            return redirect('admin-ticket-detail', pk=ticket.pk)
        if 'send_reply' in request.POST and reply_form.is_valid():
            reply = reply_form.save(commit=False)
            reply.ticket = ticket
            reply.author = request.user
            reply.save()
            if ticket.status == 'open':
                ticket.status = 'in_progress'
                ticket.save(update_fields=['status', 'updated_at'])
            messages.success(request, 'Reply sent to ticket.')
            return redirect('admin-ticket-detail', pk=ticket.pk)
    return _render_admin(
        request,
        'dashboard/ticket_detail.html',
        f'Ticket #{ticket.pk}',
        'Customer care',
        ticket=ticket,
        form=form,
        reply_form=reply_form,
    )
