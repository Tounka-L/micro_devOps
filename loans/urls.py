from django.urls import path
from . import views

app_name = 'loans'

urlpatterns = [
    path('', views.loan_list, name='loan_list'),
    path('nouveau/', views.loan_create, name='loan_create'),
    path('nouveau/client/<int:client_id>/', views.loan_create, name='loan_create_for_client'),
    path('<int:pk>/', views.loan_detail, name='loan_detail'),
    path('<int:pk>/modifier/', views.loan_update, name='loan_update'),
    path('<int:pk>/supprimer/', views.loan_delete, name='loan_delete'),
    path('<int:pk>/valider/<str:action>/', views.validate_loan, name='validate_loan'),
    path('<int:pk>/activer/', views.activate_loan, name='activate_loan'),
    path('client/<int:client_id>/', views.client_loans, name='client_loans'),
]
