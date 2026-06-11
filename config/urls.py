from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),

    path('authentification/', include('authentification.urls')),
    path('clients/', include('clients.urls')),
    path('loans/', include('loans.urls')),

    # Dashboard à la racine
    path('', include('payments.urls')),

    # Éventuellement aussi accessible via /payments/
    path('payments/', include('payments.urls')),
]