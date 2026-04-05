from django.urls import path

from .views import ticket_detail, ticket_list

urlpatterns = [
    path('', ticket_list, name='support-list'),
    path('<int:pk>/', ticket_detail, name='support-detail'),
]
