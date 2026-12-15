from django.urls import path

from . import views

app_name = "wallets"

urlpatterns = [
    path("", views.wallet_list, name="wallet_list"),
    path("nova/", views.wallet_create, name="wallet_create"),
    path("<int:pk>/editar/", views.wallet_update, name="wallet_update"),
    path("<int:pk>/excluir/", views.wallet_delete, name="wallet_delete"),
]