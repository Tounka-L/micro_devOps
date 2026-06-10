from django.urls import path
from .views import (
    payment_list,
    payment_detail,
    record_payment,
    payment_create,
    payment_update,
    payment_delete,
    loan_payments,
)

app_name = 'payments'

urlpatterns = [
    path('', payment_list, name='payment_list'),
    path('nouveau/', payment_create, name='payment_create'),
    path('enregistrer/<int:loan_id>/', record_payment, name='record_payment'),
    path('<int:pk>/', payment_detail, name='payment_detail'),
    path('<int:pk>/modifier/', payment_update, name='payment_update'),
    path('<int:pk>/supprimer/', payment_delete, name='payment_delete'),
    path('pret/<int:loan_id>/', loan_payments, name='loan_payments'),
]
