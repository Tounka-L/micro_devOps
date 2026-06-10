from django.urls import path
from .views import (
    client_list,
    client_create,
    client_update,
    client_detail,
    client_delete,
)

app_name = 'clients'

urlpatterns = [
    path('', client_list, name='client_list'),
    path('nouveau/', client_create, name='client_create'),
    path('<int:pk>/', client_detail, name='client_detail'),
    path('<int:pk>/modifier/', client_update, name='client_update'),
    path('<int:pk>/supprimer/', client_delete, name='client_delete'),
]
