from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django_ratelimit.decorators import ratelimit

from .forms import SupportTicketForm, TicketReplyForm
from .models import SupportTicket, TicketReply


@login_required
@ratelimit(key='user', rate='5/h', method='POST', block=True)
def ticket_list(request):
    form = SupportTicketForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        ticket = form.save(commit=False)
        ticket.user = request.user
        ticket.save()
        messages.success(request, 'تیکت پشتیبانی ایجاد شد.')
        return redirect('support-list')
    tickets = SupportTicket.objects.filter(user=request.user)
    return render(request, 'supportdesk/tickets.html', {'form': form, 'tickets': tickets})


@login_required
def ticket_detail(request, pk):
    ticket = get_object_or_404(SupportTicket.objects.prefetch_related('replies__author'), pk=pk, user=request.user)
    form = TicketReplyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        reply = form.save(commit=False)
        reply.ticket = ticket
        reply.author = request.user
        reply.save()
        if ticket.status == 'open':
            ticket.status = 'in_progress'
            ticket.save(update_fields=['status'])
        messages.success(request, 'پاسخ شما ارسال شد.')
        return redirect('support-detail', pk=ticket.pk)
    return render(request, 'supportdesk/ticket_detail.html', {'ticket': ticket, 'form': form})
