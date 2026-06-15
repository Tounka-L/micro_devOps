from django.urls import path
from .views import (
    loan_list,
    loan_create,
    loan_detail,
    loan_update,
    validate_loan,
    activate_loan,
    loan_delete,
    client_loans,
    loan_simulation,
)

app_name = 'loans'

urlpatterns = [
    path('', loan_list, name='loan_list'),
    path('simulation/', loan_simulation, name='loan_simulation'),
    path('nouveau/', loan_create, name='loan_create'),
    path('client/<int:client_id>/nouveau/', loan_create, name='loan_create_for_client'),
    path('<int:pk>/', loan_detail, name='loan_detail'),
    path('<int:pk>/modifier/', loan_update, name='loan_update'),
    path('<int:pk>/valider/<str:action>/', validate_loan, name='validate_loan'),
    path('<int:pk>/activer/', activate_loan, name='activate_loan'),
    path('<int:pk>/supprimer/', loan_delete, name='loan_delete'),
    path('client/<int:client_id>/', client_loans, name='client_loans'),
]
