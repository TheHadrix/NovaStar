from django import forms

from apps.accounts.models import Address


class CartUpdateForm(forms.Form):
    quantity = forms.IntegerField(min_value=1)


class CouponApplyForm(forms.Form):
    code = forms.CharField(max_length=30)


class CheckoutAddressForm(forms.Form):
    shipping_address = forms.ModelChoiceField(queryset=Address.objects.none())
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'rows': 3}))

    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user')
        super().__init__(*args, **kwargs)
        self.fields['shipping_address'].queryset = user.addresses.all()


class PaymentSimulationForm(forms.Form):
    payment_method = forms.ChoiceField(choices=[('card', 'Card'), ('cash', 'Cash on delivery')])
    simulation = forms.ChoiceField(
        choices=[('success', 'Simulate success'), ('failed', 'Simulate failure')],
        help_text='Used only for the mock gateway in this phase.',
    )
