from apps.catalog.models import Category
from apps.orders.cart import Cart


def shop_context(request):
    return {
        'nav_categories': Category.objects.filter(parent=None)[:8],
        'cart': Cart(request),
    }
