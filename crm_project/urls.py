from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    path('accounts/', include('apps.accounts.urls')),
    path('dashboard/', include('apps.accounts.dashboard_urls')),
    path('crm/', include('apps.crm.urls')),
    path('quotations/', include('apps.quotations.urls')),
    path('invoices/', include('apps.invoices.urls')),
    # API endpoints
    path('api/v1/', include('apps.accounts.api_urls')),
    path('api/v1/crm/', include('apps.crm.api_urls')),
    path('api/v1/quotations/', include('apps.quotations.api_urls')),
    path('api/v1/invoices/', include('apps.invoices.api_urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

admin.site.site_header = "CRM Administration"
admin.site.site_title = "CRM Admin"
admin.site.index_title = "Welcome to CRM Admin"
