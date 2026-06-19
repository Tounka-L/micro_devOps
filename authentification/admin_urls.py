from django.urls import path
from . import admin_views

app_name = 'admin_panel'

urlpatterns = [
    path('login/', admin_views.admin_login_view, name='login'),
    path('', admin_views.panel_view, name='panel'),
    path('clients/', admin_views.clients_view, name='clients'),
    path('loans/', admin_views.loans_view, name='loans'),
    path('payments/', admin_views.payments_view, name='payments'),
    path('users/', admin_views.users_view, name='users'),
    path('reports/', admin_views.reports_view, name='reports'),
    path('security/', admin_views.security_view, name='security'),
]
