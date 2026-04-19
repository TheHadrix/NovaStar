from django import forms

from .models import SupportTicket, TicketReply


class SupportTicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ('subject', 'priority', 'message')
        widgets = {'message': forms.Textarea(attrs={'rows': 5})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['subject'].label = 'موضوع'
        self.fields['priority'].label = 'اولویت'
        self.fields['message'].label = 'پیام'
        self.fields['subject'].widget.attrs['class'] = 'form-control'
        self.fields['priority'].widget.attrs['class'] = 'form-select'
        self.fields['message'].widget.attrs['class'] = 'form-control'


class TicketReplyForm(forms.ModelForm):
    class Meta:
        model = TicketReply
        fields = ('message',)
        widgets = {'message': forms.Textarea(attrs={'rows': 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['message'].label = 'متن پاسخ'
        self.fields['message'].widget.attrs['class'] = 'form-control'
