from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('', views.payment_list, name='payment_list'),
    path('nouveau/', views.payment_create, name='payment_create'),
    path('nouveau/pret/<int:loan_id>/', views.payment_create, name='payment_create_for_loan'),
    path('<int:pk>/', views.payment_detail, name='payment_detail'),
    path('<int:pk>/modifier/', views.payment_update, name='payment_update'),
    path('<int:pk>/supprimer/', views.payment_delete, name='payment_delete'),
    path('<int:pk>/recu/', views.payment_receipt, name='payment_receipt'),
    path('pret/<int:loan_id>/enregistrer/', views.record_payment, name='record_payment'),
    path('pret/<int:loan_id>/historique/', views.loan_payments, name='loan_payments'),
]
