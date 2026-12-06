from django.urls import path

from . import views

app_name = "categories"

urlpatterns = [
    path("", views.category_list, name="category_list"),
    path("nova/", views.category_create, name="category_create"),
    path("<int:pk>/editar/", views.category_update, name="category_update"),
    path("<int:pk>/excluir/", views.category_delete, name="category_delete"),
]