from django.contrib import admin
<<<<<<< HEAD
from django.urls import include, path
from django.conf.urls.static import static
from django.views.generic import RedirectView


=======
from django.urls import path, include
>>>>>>> 69956f048ba203757ea88e40ae565552ebf1263c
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
<<<<<<< HEAD
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)


    path('authentification/', include('authentification.urls')),
    path('clients/', include('clients.urls')),
    path('loans/', include('loans.urls')),

    # Dashboard à la racine
    path('', include('payments.urls')),

    # Éventuellement aussi accessible via /payments/
    path('payments/', include('payments.urls')),

=======
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
>>>>>>> 69956f048ba203757ea88e40ae565552ebf1263c
