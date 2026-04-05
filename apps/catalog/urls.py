from django.urls import path

from .views import home, product_detail, product_list, search

urlpatterns = [
    path('', home, name='home'),
    path('shop/', product_list, name='product-list'),
    path('shop/category/<slug:category_slug>/', product_list, name='product-list-by-category'),
    path('shop/search/', search, name='product-search'),
    path('products/<slug:slug>/', product_detail, name='product-detail'),
]
