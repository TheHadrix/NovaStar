from django import forms
from django.contrib.auth import get_user_model
from django.forms.widgets import ClearableFileInput

from apps.catalog.models import Category, Product, ProductImage
from apps.orders.models import Coupon, Order
from apps.supportdesk.models import SupportTicket, TicketReply

User = get_user_model()


class MultipleFileInput(ClearableFileInput):
    allow_multiple_selected = True


class ProductAdminForm(forms.ModelForm):
    tag_names = forms.CharField(required=False, help_text='Comma-separated tags')
    gallery_images = forms.FileField(required=False, widget=MultipleFileInput(attrs={'accept': 'image/*'}))

    class Meta:
        model = Product
        fields = [
            'name', 'sku', 'category', 'short_description', 'description',
            'price', 'compare_at_price', 'inventory', 'status', 'featured', 'image',
        ]
        widgets = {'description': forms.Textarea(attrs={'rows': 5})}

    def __init__(self, *args, **kwargs):
        self.request = kwargs.pop('request', None)
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.fields['tag_names'].initial = ', '.join(self.instance.tags.names())

    def save(self, commit=True):
        product = super().save(commit=commit)
        if product.pk:
            tags = [tag.strip() for tag in self.cleaned_data.get('tag_names', '').split(',') if tag.strip()]
            product.tags.set(tags)
            if self.request:
                for image in self.request.FILES.getlist('gallery_images'):
                    ProductImage.objects.create(product=product, image=image, alt_text=product.name)
        return product


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'parent', 'description']
        widgets = {'description': forms.Textarea(attrs={'rows': 4})}


class CouponAdminForm(forms.ModelForm):
    class Meta:
        model = Coupon
        fields = [
            'code', 'description', 'discount_type', 'value', 'active',
            'valid_from', 'valid_to', 'usage_limit',
        ]
        widgets = {
            'valid_from': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
            'valid_to': forms.DateTimeInput(attrs={'type': 'datetime-local'}),
        }


class CustomerAdminForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone', 'is_active', 'is_staff']


class OrderAdminForm(forms.ModelForm):
    status_note = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    class Meta:
        model = Order
        fields = ['status', 'payment_status', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 4})}


class SupportTicketAdminForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ['subject', 'status', 'priority', 'assigned_to', 'message']
        widgets = {'message': forms.Textarea(attrs={'rows': 5})}


class TicketReplyAdminForm(forms.ModelForm):
    class Meta:
        model = TicketReply
        fields = ['message']
        widgets = {'message': forms.Textarea(attrs={'rows': 4})}
