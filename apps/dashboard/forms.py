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
    tag_names = forms.CharField(required=False, help_text='برچسب‌ها را با ویرگول جدا کنید')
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
        labels = {
            'name': 'نام',
            'sku': 'شناسه کالا',
            'category': 'دسته‌بندی',
            'short_description': 'توضیح کوتاه',
            'description': 'توضیحات',
            'price': 'قیمت',
            'compare_at_price': 'قیمت قبل',
            'inventory': 'موجودی',
            'status': 'وضعیت',
            'featured': 'ویژه',
            'image': 'تصویر اصلی',
            'tag_names': 'برچسب‌ها',
            'gallery_images': 'گالری تصاویر',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            if getattr(field.widget, 'input_type', None) == 'checkbox':
                field.widget.attrs['class'] = 'form-check-input'
            elif name in ['category', 'status']:
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'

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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['name'].label = 'نام'
        self.fields['parent'].label = 'دسته والد'
        self.fields['description'].label = 'توضیحات'
        self.fields['name'].widget.attrs['class'] = 'form-control'
        self.fields['parent'].widget.attrs['class'] = 'form-select'
        self.fields['description'].widget.attrs['class'] = 'form-control'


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

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            'code': 'کد',
            'description': 'توضیحات',
            'discount_type': 'نوع تخفیف',
            'value': 'مقدار',
            'active': 'فعال',
            'valid_from': 'شروع اعتبار',
            'valid_to': 'پایان اعتبار',
            'usage_limit': 'حد استفاده',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            if getattr(field.widget, 'input_type', None) == 'checkbox':
                field.widget.attrs['class'] = 'form-check-input'
            elif name == 'discount_type':
                field.widget.attrs['class'] = 'form-select'
            else:
                field.widget.attrs['class'] = 'form-control'


class CustomerAdminForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['username', 'first_name', 'last_name', 'email', 'phone', 'is_active', 'is_staff']

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            'username': 'نام کاربری',
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'email': 'ایمیل',
            'phone': 'شماره موبایل',
            'is_active': 'فعال',
            'is_staff': 'مدیر',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            field.widget.attrs['class'] = 'form-check-input' if getattr(field.widget, 'input_type', None) == 'checkbox' else 'form-control'


class OrderAdminForm(forms.ModelForm):
    status_note = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    class Meta:
        model = Order
        fields = ['status', 'payment_status', 'notes']
        widgets = {'notes': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['status'].label = 'وضعیت سفارش'
        self.fields['payment_status'].label = 'وضعیت پرداخت'
        self.fields['notes'].label = 'یادداشت'
        self.fields['status_note'].label = 'یادداشت وضعیت'
        self.fields['status'].widget.attrs['class'] = 'form-select'
        self.fields['payment_status'].widget.attrs['class'] = 'form-select'
        self.fields['notes'].widget.attrs['class'] = 'form-control'
        self.fields['status_note'].widget.attrs['class'] = 'form-control'


class SupportTicketAdminForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ['subject', 'status', 'priority', 'assigned_to', 'message']
        widgets = {'message': forms.Textarea(attrs={'rows': 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['subject'].label = 'موضوع'
        self.fields['status'].label = 'وضعیت'
        self.fields['priority'].label = 'اولویت'
        self.fields['assigned_to'].label = 'مسئول رسیدگی'
        self.fields['message'].label = 'پیام'
        self.fields['subject'].widget.attrs['class'] = 'form-control'
        self.fields['status'].widget.attrs['class'] = 'form-select'
        self.fields['priority'].widget.attrs['class'] = 'form-select'
        self.fields['assigned_to'].widget.attrs['class'] = 'form-select'
        self.fields['message'].widget.attrs['class'] = 'form-control'


class TicketReplyAdminForm(forms.ModelForm):
    class Meta:
        model = TicketReply
        fields = ['message']
        widgets = {'message': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['message'].label = 'متن پاسخ'
        self.fields['message'].widget.attrs['class'] = 'form-control'
