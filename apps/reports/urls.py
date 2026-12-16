from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.report_overview, name="overview"),
    path("exportar/excel/", views.export_xlsx, name="export_xlsx"),
    path("exportar/pdf/", views.export_pdf, name="export_pdf"),
]