from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from apps.dashboard.views import admin_dashboard

urlpatterns = [
    path('django-admin/', admin.site.urls),
    path('admin/', admin_dashboard, name='admin-dashboard'),
    path('', include('apps.catalog.urls')),
    path('account/', include('apps.accounts.urls')),
    path('orders/', include('apps.orders.urls')),
    path('support/', include('apps.supportdesk.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
