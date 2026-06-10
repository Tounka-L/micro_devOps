from django.contrib import admin
from django.urls import include, path
from django.conf import settings
from django.conf.urls.static import static
from authentification.views import home_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', home_view, name='home'),
    path('authentification/', include('authentification.urls')),
    path('dashboard/', include('authentification.dashboard_urls')),
    path('clients/', include('clients.urls')),
    path('loans/', include('loans.urls')),
    path('payments/', include('payments.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
