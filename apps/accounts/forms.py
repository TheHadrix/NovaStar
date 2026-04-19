from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Address, User


class SignUpForm(UserCreationForm):
    class Meta:
        model = User
        fields = ('username', 'phone', 'password1', 'password2')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            'username': 'نام کاربری',
            'phone': 'شماره موبایل',
            'password1': 'رمز عبور',
            'password2': 'تکرار رمز عبور',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            field.widget.attrs['class'] = 'form-control'


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'avatar')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'email': 'ایمیل',
            'phone': 'شماره موبایل',
            'avatar': 'تصویر پروفایل',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            field.widget.attrs['class'] = 'form-control'


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        exclude = ('user',)
        widgets = {
            'line1': forms.Textarea(attrs={'rows': 2}),
            'line2': forms.Textarea(attrs={'rows': 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        labels = {
            'title': 'عنوان آدرس',
            'full_name': 'نام کامل',
            'phone': 'شماره تماس',
            'line1': 'آدرس اصلی',
            'line2': 'آدرس تکمیلی',
            'city': 'شهر',
            'state': 'استان',
            'postal_code': 'کد پستی',
            'country': 'کشور',
            'is_default': 'آدرس پیش‌فرض',
        }
        for name, field in self.fields.items():
            field.label = labels.get(name, field.label)
            if getattr(field.widget, 'input_type', None) == 'checkbox':
                field.widget.attrs['class'] = 'form-check-input'
            else:
                field.widget.attrs['class'] = 'form-control'
