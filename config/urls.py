from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static


urlpatterns = [
    path('', include(('authentification.urls', 'authentification'), namespace='home')),
    path('admin/', admin.site.urls),

    path('authentification/', include(('authentification.urls', 'authentification'), namespace='authentification')),
    path('clients/', include(('clients.urls', 'clients'), namespace='clients')),
    path('loans/', include(('loans.urls', 'loans'), namespace='loans')),
    path('payments/', include(('payments.urls', 'payments'), namespace='payments')),

    path('panel/', include(('authentification.admin_urls', 'admin_panel'), namespace='admin_panel')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)