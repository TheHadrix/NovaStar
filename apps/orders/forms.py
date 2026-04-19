from django import forms

from apps.accounts.models import Address


class CartUpdateForm(forms.Form):
    quantity = forms.IntegerField(min_value=1, label='تعداد')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['quantity'].widget.attrs['class'] = 'form-control'


class CouponApplyForm(forms.Form):
    code = forms.CharField(max_length=30, label='کد تخفیف')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['code'].widget.attrs['class'] = 'form-control'


class CheckoutAddressForm(forms.Form):
    shipping_address = forms.ModelChoiceField(queryset=Address.objects.none())
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}), label='یادداشت')

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.fields['shipping_address'].queryset = user.addresses.all()
        self.fields['shipping_address'].widget.attrs['class'] = 'form-select'
        self.fields['notes'].widget.attrs['class'] = 'form-control'


class PaymentSimulationForm(forms.Form):
    payment_method = forms.ChoiceField(choices=[('card', 'کارت بانکی'), ('cash', 'پرداخت در محل')], label='روش پرداخت')
    simulation = forms.ChoiceField(
        choices=[('success', 'شبیه‌سازی پرداخت موفق'), ('failed', 'شبیه‌سازی پرداخت ناموفق')],
        help_text='این گزینه فقط برای درگاه آزمایشی این مرحله استفاده می‌شود.',
        label='وضعیت پرداخت',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['payment_method'].widget.attrs['class'] = 'form-select'
        self.fields['simulation'].widget.attrs['class'] = 'form-select'
