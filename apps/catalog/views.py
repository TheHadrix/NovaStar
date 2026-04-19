from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string

from apps.accounts.models import WishlistItem
from apps.orders.cart import Cart
from apps.orders.models import OrderItem

from .forms import AddToCartForm, ProductFilter, ReviewForm
from .models import Category, Product, ProductReview


def home(request):
    featured_products = Product.objects.filter(status='active', featured=True)[:8]
    new_arrivals = Product.objects.filter(status='active')[:8]
    top_categories = Category.objects.filter(parent=None).annotate(product_count=Count('products'))[:6]
    wishlisted_product_ids = []
    if request.user.is_authenticated:
        wishlisted_product_ids = list(
            WishlistItem.objects.filter(user=request.user).values_list('product_id', flat=True)
        )
    return render(request, 'catalog/home.html', {
        'featured_products': featured_products,
        'new_arrivals': new_arrivals,
        'top_categories': top_categories,
        'wishlisted_product_ids': wishlisted_product_ids,
    })


def product_list(request, category_slug=None):
    products = Product.objects.filter(status='active').select_related('category').prefetch_related('tags')
    category = None
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)

    product_filter = ProductFilter(request.GET, queryset=products)
    paginator = Paginator(product_filter.qs.distinct(), 12)
    page_obj = paginator.get_page(request.GET.get('page'))
    wishlisted_product_ids = []
    if request.user.is_authenticated:
        wishlisted_product_ids = list(
            WishlistItem.objects.filter(user=request.user).values_list('product_id', flat=True)
        )
    context = {
        'filter': product_filter,
        'page_obj': page_obj,
        'category': category,
        'wishlisted_product_ids': wishlisted_product_ids,
    }

    if getattr(request, 'htmx', False):
        html = render_to_string('catalog/partials/product_grid.html', context, request=request)
        return HttpResponse(html)
    return render(request, 'catalog/product_list.html', context)


def product_detail(request, slug):
    product = get_object_or_404(
        Product.objects.select_related('category').prefetch_related('reviews__user', 'tags', 'gallery_images'),
        slug=slug,
        status='active',
    )
    form = AddToCartForm(request.POST or None)
    review_form = ReviewForm(request.POST or None, prefix='review')

    if request.method == 'POST' and 'add_to_cart' in request.POST and form.is_valid():
        Cart(request).add(product=product, quantity=form.cleaned_data['quantity'])
        messages.success(request, f'{product.name} به سبد خرید شما اضافه شد.')
        return redirect('cart-detail')

    can_review = request.user.is_authenticated and OrderItem.objects.filter(order__user=request.user, order__payment_status='paid', product=product).exists()
    if request.method == 'POST' and 'submit_review' in request.POST and can_review and review_form.is_valid():
        ProductReview.objects.update_or_create(
            user=request.user,
            product=product,
            defaults={**review_form.cleaned_data, 'is_approved': False},
        )
        messages.success(request, 'دیدگاه شما برای بررسی ثبت شد.')
        return redirect(product.get_absolute_url())

    related_products = Product.objects.filter(status='active').filter(
        Q(category=product.category) | Q(tags__in=product.tags.all())
    ).exclude(pk=product.pk).distinct()[:4]
    wishlisted_product_ids = []
    if request.user.is_authenticated:
        wishlisted_product_ids = list(
            WishlistItem.objects.filter(user=request.user).values_list('product_id', flat=True)
        )
    return render(request, 'catalog/product_detail.html', {
        'product': product,
        'form': form,
        'review_form': review_form,
        'can_review': can_review,
        'related_products': related_products,
        'wishlisted_product_ids': wishlisted_product_ids,
        'is_wishlisted': request.user.is_authenticated and product.id in wishlisted_product_ids,
    })


def search(request):
    request.GET = request.GET.copy()
    if 'q' in request.GET:
        request.GET['q'] = request.GET.get('q', '').strip()
    return product_list(request)
