from django.urls import path

from . import views

app_name = "transactions"

urlpatterns = [
    path("", views.transaction_list, name="transaction_list"),
    path("nova/", views.transaction_create, name="transaction_create"),
    path("<int:pk>/editar/", views.transaction_update, name="transaction_update"),
    path("<int:pk>/excluir/", views.transaction_delete, name="transaction_delete"),
]