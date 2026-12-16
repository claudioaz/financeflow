from django.urls import path

from . import views

app_name = "goals"

urlpatterns = [
    path("", views.goal_list, name="goal_list"),
    path("nova/", views.goal_create, name="goal_create"),
    path("<int:pk>/", views.goal_detail, name="goal_detail"),
    path("<int:pk>/editar/", views.goal_update, name="goal_update"),
    path("<int:pk>/excluir/", views.goal_delete, name="goal_delete"),
    path("contribuicoes/<int:pk>/excluir/", views.contribution_delete, name="contribution_delete"),
]