from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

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

        self.fields['username'].help_text = 'الزامی. حداکثر 150 کاراکتر. فقط حروف، اعداد و نویسه‌های @/./+/-/_ مجاز هستند.'
        self.fields['username'].error_messages['required'] = 'وارد کردن نام کاربری الزامی است.'
        self.fields['username'].error_messages['unique'] = 'این نام کاربری قبلا ثبت شده است.'
        for validator in self.fields['username'].validators:
            code = getattr(validator, 'code', '')
            if code == 'invalid':
                validator.message = 'نام کاربری فقط می‌تواند شامل حروف، اعداد و نویسه‌های @/./+/-/_ باشد.'

        self.fields['password1'].help_text = (
            '<ul class="help-list">'
            '<li>رمز عبور نباید بیش از حد به اطلاعات شخصی شما شبیه باشد.</li>'
            '<li>رمز عبور باید حداقل 8 کاراکتر داشته باشد.</li>'
            '<li>رمز عبور نباید از رمزهای عبور رایج باشد.</li>'
            '<li>رمز عبور نباید فقط شامل اعداد باشد.</li>'
            '</ul>'
        )
        self.fields['password1'].error_messages['required'] = 'وارد کردن رمز عبور الزامی است.'
        self.fields['password2'].help_text = 'برای تایید، همان رمز عبور قبلی را دوباره وارد کنید.'
        self.fields['password2'].error_messages['required'] = 'تکرار رمز عبور الزامی است.'
        self.error_messages['password_mismatch'] = 'دو رمز عبور واردشده با هم مطابقت ندارند.'


class LoginForm(AuthenticationForm):
    username = forms.CharField(
        label='نام کاربری',
        error_messages={'required': 'وارد کردن نام کاربری الزامی است.'},
        widget=forms.TextInput(attrs={'autofocus': True, 'class': 'form-control'}),
    )
    password = forms.CharField(
        label='رمز عبور',
        strip=False,
        error_messages={'required': 'وارد کردن رمز عبور الزامی است.'},
        widget=forms.PasswordInput(attrs={'autocomplete': 'current-password', 'class': 'form-control'}),
    )

    error_messages = {
        'invalid_login': 'نام کاربری یا رمز عبور نادرست است. لطفا دوباره تلاش کنید.',
        'inactive': 'این حساب کاربری غیرفعال است.',
    }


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
