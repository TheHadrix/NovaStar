from django import forms

from .models import SupportTicket, TicketReply


class SupportTicketForm(forms.ModelForm):
    class Meta:
        model = SupportTicket
        fields = ('subject', 'priority', 'message')
        widgets = {'message': forms.Textarea(attrs={'rows': 5})}


class TicketReplyForm(forms.ModelForm):
    class Meta:
        model = TicketReply
        fields = ('message',)
        widgets = {'message': forms.Textarea(attrs={'rows': 4})}
