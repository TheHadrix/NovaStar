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
        {'label': 'صفحه اصلی', 'visits': 1540},
        {'label': 'فروشگاه', 'visits': 1220},
        {'label': 'تسویه حساب', 'visits': 410},
        {'label': 'پشتیبانی', 'visits': 175},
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
        'نمای کلی',
        'عملیات',
        best_sellers=Product.objects.annotate(quantity_sold=Sum('order_items__quantity')).order_by('-quantity_sold')[:6],
        recent_orders=Order.objects.select_related('user')[:8],
        support_tickets=SupportTicket.objects.select_related('user')[:6],
    )


@staff_member_required(login_url='login')
def admin_products(request):
    form = ProductAdminForm(request.POST or None, request.FILES or None, request=request)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'محصول ایجاد شد.')
        return redirect('admin-products')
    return _render_admin(
        request,
        'dashboard/products.html',
        'محصولات',
        'مدیریت فروشگاه',
        products=Product.objects.select_related('category').prefetch_related('tags', 'gallery_images').order_by('-created_at'),
        form=form,
    )


@staff_member_required(login_url='login')
def admin_product_edit(request, pk):
    product = get_object_or_404(Product.objects.prefetch_related('gallery_images', 'tags'), pk=pk)
    form = ProductAdminForm(request.POST or None, request.FILES or None, instance=product, request=request)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'محصول به‌روزرسانی شد.')
        return redirect('admin-products')
    return _render_admin(
        request,
        'dashboard/entity_form.html',
        'ویرایش محصول',
        'مدیریت فروشگاه',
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
        messages.success(request, 'محصول حذف شد.')
        return redirect('admin-products')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'حذف محصول', 'مدیریت فروشگاه', object_label=product.name)


@staff_member_required(login_url='login')
def admin_categories(request):
    form = CategoryAdminForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'دسته‌بندی ذخیره شد.')
        return redirect('admin-categories')
    return _render_admin(
        request,
        'dashboard/categories.html',
        'دسته‌بندی‌ها و برچسب‌ها',
        'ساختار فروشگاه',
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
        messages.success(request, 'دسته‌بندی به‌روزرسانی شد.')
        return redirect('admin-categories')
    return _render_admin(request, 'dashboard/entity_form.html', 'ویرایش دسته‌بندی', 'ساختار فروشگاه', form=form, object_label=category.name)


@staff_member_required(login_url='login')
def admin_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == 'POST':
        category.delete()
        if getattr(request, 'htmx', False):
            return HttpResponse('')
        messages.success(request, 'دسته‌بندی حذف شد.')
        return redirect('admin-categories')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'حذف دسته‌بندی', 'ساختار فروشگاه', object_label=category.name)


@staff_member_required(login_url='login')
def admin_orders(request):
    return _render_admin(
        request,
        'dashboard/orders.html',
        'سفارش‌ها',
        'مدیریت سفارش',
        orders=Order.objects.select_related('user', 'coupon').prefetch_related('items', 'status_updates').order_by('-created_at'),
    )


@staff_member_required(login_url='login')
def admin_order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('user', 'coupon').prefetch_related('items', 'status_updates', 'payment_attempts'), pk=pk)
    form = OrderAdminForm(request.POST or None, instance=order)
    if request.method == 'POST' and form.is_valid():
        previous_status = order.status
        order = form.save()
        note = form.cleaned_data.get('status_note') or 'سفارش از پنل مدیریت به‌روزرسانی شد.'
        if previous_status != order.status or note:
            OrderStatusUpdate.objects.create(order=order, status=order.status, note=note)
        if request.POST.get('action') == 'refund':
            order.status = 'refunded'
            order.payment_status = 'refunded'
            order.save(update_fields=['status', 'payment_status', 'updated_at'])
            OrderStatusUpdate.objects.create(order=order, status='refunded', note='بازپرداخت از پنل مدیریت ثبت شد.')
            messages.success(request, 'بازپرداخت با موفقیت ثبت شد.')
        else:
            messages.success(request, 'سفارش به‌روزرسانی شد.')
        return redirect('admin-order-detail', pk=order.pk)
    return _render_admin(request, 'dashboard/order_detail.html', f'سفارش {order.order_number}', 'مدیریت سفارش', order=order, form=form)


@staff_member_required(login_url='login')
def admin_customers(request):
    return _render_admin(
        request,
        'dashboard/customers.html',
        'مشتریان',
        'CRM',
        customers=User.objects.annotate(order_count=Count('orders')).order_by('-date_joined'),
    )


@staff_member_required(login_url='login')
def admin_customer_edit(request, pk):
    customer = get_object_or_404(User, pk=pk)
    form = CustomerAdminForm(request.POST or None, instance=customer)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'پروفایل مشتری به‌روزرسانی شد.')
        return redirect('admin-customers')
    return _render_admin(request, 'dashboard/entity_form.html', 'ویرایش مشتری', 'CRM', form=form, object_label=str(customer))


@staff_member_required(login_url='login')
def admin_customer_delete(request, pk):
    customer = get_object_or_404(User, pk=pk)
    if request.user == customer:
        messages.error(request, 'نمی‌توانید حساب کاربری خودتان را از این پنل حذف کنید.')
        return redirect('admin-customers')
    if request.method == 'POST':
        customer.delete()
        messages.success(request, 'مشتری حذف شد.')
        return redirect('admin-customers')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'حذف مشتری', 'CRM', object_label=str(customer))


@staff_member_required(login_url='login')
def admin_coupons(request):
    form = CouponAdminForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'کد تخفیف ذخیره شد.')
        return redirect('admin-coupons')
    return _render_admin(
        request,
        'dashboard/coupons.html',
        'کدهای تخفیف',
        'پروموشن',
        coupons=Coupon.objects.order_by('-valid_to'),
        form=form,
    )


@staff_member_required(login_url='login')
def admin_coupon_edit(request, pk):
    coupon = get_object_or_404(Coupon, pk=pk)
    form = CouponAdminForm(request.POST or None, instance=coupon)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'کد تخفیف به‌روزرسانی شد.')
        return redirect('admin-coupons')
    return _render_admin(request, 'dashboard/entity_form.html', 'ویرایش کد تخفیف', 'پروموشن', form=form, object_label=coupon.code)


@staff_member_required(login_url='login')
def admin_coupon_delete(request, pk):
    coupon = get_object_or_404(Coupon, pk=pk)
    if request.method == 'POST':
        coupon.delete()
        messages.success(request, 'کد تخفیف حذف شد.')
        return redirect('admin-coupons')
    return _render_admin(request, 'dashboard/confirm_delete.html', 'حذف کد تخفیف', 'پروموشن', object_label=coupon.code)


@staff_member_required(login_url='login')
def admin_reviews(request):
    return _render_admin(
        request,
        'dashboard/reviews.html',
        'دیدگاه‌ها',
        'صف بررسی',
        reviews=ProductReview.objects.select_related('product', 'user').order_by('-created_at'),
    )


@staff_member_required(login_url='login')
def admin_review_toggle(request, pk):
    review = get_object_or_404(ProductReview.objects.select_related('product', 'user'), pk=pk)
    review.is_approved = not review.is_approved
    review.save(update_fields=['is_approved'])
    if getattr(request, 'htmx', False):
        return render(request, 'dashboard/partials/review_card.html', {'review': review})
    messages.success(request, 'وضعیت بررسی دیدگاه به‌روزرسانی شد.')
    return redirect('admin-reviews')


@staff_member_required(login_url='login')
def admin_review_delete(request, pk):
    review = get_object_or_404(ProductReview, pk=pk)
    review.delete()
    if getattr(request, 'htmx', False):
        return HttpResponse('')
    messages.success(request, 'دیدگاه حذف شد.')
    return redirect('admin-reviews')


@staff_member_required(login_url='login')
def admin_support(request):
    return _render_admin(
        request,
        'dashboard/support.html',
        'تیکت‌های پشتیبانی',
        'خدمات مشتری',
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
            messages.success(request, 'تیکت به‌روزرسانی شد.')
            return redirect('admin-ticket-detail', pk=ticket.pk)
        if 'send_reply' in request.POST and reply_form.is_valid():
            reply = reply_form.save(commit=False)
            reply.ticket = ticket
            reply.author = request.user
            reply.save()
            if ticket.status == 'open':
                ticket.status = 'in_progress'
                ticket.save(update_fields=['status', 'updated_at'])
            messages.success(request, 'پاسخ برای تیکت ارسال شد.')
            return redirect('admin-ticket-detail', pk=ticket.pk)
    return _render_admin(
        request,
        'dashboard/ticket_detail.html',
        f'تیکت #{ticket.pk}',
        'خدمات مشتری',
        ticket=ticket,
        form=form,
        reply_form=reply_form,
    )
