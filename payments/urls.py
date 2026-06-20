from django.urls import path

from . import views

urlpatterns = [
    path('', views.payment_list, name='payment_list'),
    path('nouveau/', views.payment_create, name='payment_create'),
    path('enregistrer/<int:loan_id>/', views.record_payment, name='record_payment'),
    path('<int:pk>/', views.payment_detail, name='payment_detail'),
    path('<int:pk>/modifier/', views.payment_update, name='payment_update'),
    path('<int:pk>/supprimer/', views.payment_delete, name='payment_delete'),
    path('pret/<int:loan_id>/', views.loan_payments, name='loan_payments'),
    path('alertes/retards/', views.alertes_retards, name='alertes_retards'),
    path('<int:pk>/recu/', views.recu_paiement, name='recu_paiement'),

from .views import dashboard

urlpatterns = [
    path('', dashboard, name='dashboard'),
]
]