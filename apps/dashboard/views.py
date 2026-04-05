from datetime import timedelta

from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.shortcuts import render
from django.utils import timezone

from apps.catalog.models import Product, ProductReview
from apps.orders.models import Order
from apps.supportdesk.models import SupportTicket


@staff_member_required
def admin_dashboard(request):
    period = request.GET.get('period', '30')
    days = {'7': 7, '30': 30, '365': 365}.get(period, 30)
    start_date = timezone.now() - timedelta(days=days)
    paid_orders = Order.objects.filter(created_at__gte=start_date, payment_status='paid')

    sales_series = list(
        paid_orders.annotate(month=TruncMonth('created_at'))
        .values('month')
        .annotate(total=Sum('total_amount'))
        .order_by('month')
    )
    best_sellers = Product.objects.annotate(quantity_sold=Sum('order_items__quantity')).order_by('-quantity_sold')[:5]
    traffic_series = [
        {'label': 'Homepage', 'visits': 1540},
        {'label': 'Catalog', 'visits': 1220},
        {'label': 'Checkout', 'visits': 410},
        {'label': 'Support', 'visits': 175},
    ]
    context = {
        'period': period,
        'metrics': {
            'revenue': paid_orders.aggregate(value=Sum('total_amount'))['value'] or 0,
            'orders': paid_orders.count(),
            'customers': paid_orders.values('user').distinct().count(),
            'tickets_open': SupportTicket.objects.exclude(status__in=['resolved', 'closed']).count(),
            'reviews_pending': ProductReview.objects.filter(is_approved=False).count(),
        },
        'sales_series': sales_series,
        'best_sellers': best_sellers,
        'traffic_series': traffic_series,
        'recent_orders': Order.objects.select_related('user')[:8],
        'support_tickets': SupportTicket.objects.select_related('user')[:6],
    }
    return render(request, 'dashboard/admin_dashboard.html', context)
