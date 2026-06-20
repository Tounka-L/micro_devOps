from django.contrib import admin
from django.urls import include, path
from django.conf.urls.static import static
from django.views.generic import RedirectView


from django.conf import settings
from authentification.views import home_view

urlpatterns = [
    path('', home_view, name='home'),
    path('admin/', admin.site.urls),

    path('authentification/', include(('authentification.urls', 'authentification'), namespace='authentification')),
    path('clients/', include(('clients.urls', 'clients'), namespace='clients')),
    path('loans/', include(('loans.urls', 'loans'), namespace='loans')),
    path('payments/', include(('payments.urls', 'payments'), namespace='payments')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


    path('authentification/', include('authentification.urls')),
    path('clients/', include('clients.urls')),
    path('loans/', include('loans.urls')),

    # Dashboard à la racine
    path('', include('payments.urls')),

    # Éventuellement aussi accessible via /payments/
    path('payments/', include('payments.urls')),

