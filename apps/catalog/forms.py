from django import forms
from django.db.models import Q
import django_filters

from .models import Category, Product, ProductReview


class ProductFilter(django_filters.FilterSet):
    q = django_filters.CharFilter(method='filter_q', label='Search')
    category = django_filters.ModelChoiceFilter(queryset=Category.objects.all())
    tag = django_filters.CharFilter(method='filter_tag', label='Tag')
    min_price = django_filters.NumberFilter(field_name='price', lookup_expr='gte')
    max_price = django_filters.NumberFilter(field_name='price', lookup_expr='lte')
    featured = django_filters.BooleanFilter()

    class Meta:
        model = Product
        fields = ['category', 'featured']

    def filter_q(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(short_description__icontains=value)
        )

    def filter_tag(self, queryset, name, value):
        return queryset.filter(tags__name__icontains=value)


class AddToCartForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, initial=1)


class ReviewForm(forms.ModelForm):
    class Meta:
        model = ProductReview
        fields = ('rating', 'title', 'comment')
        widgets = {'comment': forms.Textarea(attrs={'rows': 4})}
