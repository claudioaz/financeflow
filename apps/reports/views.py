from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .exports import build_pdf, build_xlsx
from .forms import ReportFilterForm
from .selectors import build_report, default_period, resolve_period, shortcuts


def _resolve_filters(request):
    """Período e carteira a partir da URL (mesma lógica para tela e exportação)."""
    today = timezone.localdate()
    form = ReportFilterForm(request.GET or None, user=request.user)
    if form.is_valid():
        start, end = resolve_period(form.cleaned_data, today)
        wallet = form.cleaned_data.get("wallet")
    else:
        start, end = default_period(today)
        wallet = None
    return form, start, end, wallet, today


@login_required
def report_overview(request):
    form, start, end, wallet, today = _resolve_filters(request)
    report = build_report(request.user, start, end, wallet)
    report.update(
        {
            "form": form,
            "wallet": wallet,
            "shortcuts": shortcuts(today),
            "export_query": request.GET.urlencode(),
        }
    )
    return render(request, "reports/overview.html", report)


def _filename(start, end, extension):
    return f"financeflow_{start:%Y-%m-%d}_a_{end:%Y-%m-%d}.{extension}"


@login_required
def export_xlsx(request):
    _, start, end, wallet, _ = _resolve_filters(request)
    report = build_report(request.user, start, end, wallet, full_history=True)
    content = build_xlsx(report, wallet)
    response = HttpResponse(
        content,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{_filename(start, end, "xlsx")}"'
    return response


@login_required
def export_pdf(request):
    _, start, end, wallet, _ = _resolve_filters(request)
    report = build_report(request.user, start, end, wallet, full_history=True)
    content = build_pdf(report, wallet, request.user)
    response = HttpResponse(content, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{_filename(start, end, "pdf")}"'
    return response