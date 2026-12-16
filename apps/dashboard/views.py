from django.contrib.auth.decorators import login_required
from django.shortcuts import render
from django.utils import timezone

from .charts import build_charts
from .selectors import build_dashboard, parse_month


@login_required
def home(request):
    today = timezone.localdate()
    month_start = parse_month(request.GET.get("mes"), today)
    context = build_dashboard(request.user, month_start, today)
    context["charts"] = build_charts(request.user, month_start)
    return render(request, "dashboard/home.html", context)