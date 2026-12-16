from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("contas/", include("apps.accounts.urls")),
    path("categorias/", include("apps.categories.urls")),
    path("carteiras/", include("apps.wallets.urls")),
    path("transacoes/", include("apps.transactions.urls")),
    path("metas/", include("apps.goals.urls")),
    path("", include("apps.dashboard.urls")),
    path("relatorios/", include("apps.reports.urls")),
]