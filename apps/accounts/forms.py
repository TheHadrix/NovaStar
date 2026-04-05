from django import forms
from django.contrib.auth.forms import UserCreationForm

from .models import Address, User


class SignUpForm(UserCreationForm):
    email = forms.EmailField()

    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email', 'phone')


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('first_name', 'last_name', 'email', 'phone', 'avatar')


class AddressForm(forms.ModelForm):
    class Meta:
        model = Address
        exclude = ('user',)
        widgets = {
            'line1': forms.Textarea(attrs={'rows': 2}),
            'line2': forms.Textarea(attrs={'rows': 2}),
        }
