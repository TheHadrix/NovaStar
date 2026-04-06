from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path

urlpatterns = [
    path('admin/', include('apps.dashboard.urls')),
    path('', include('apps.catalog.urls')),
    path('account/', include('apps.accounts.urls')),
    path('orders/', include('apps.orders.urls')),
    path('support/', include('apps.supportdesk.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
