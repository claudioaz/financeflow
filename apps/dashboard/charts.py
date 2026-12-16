from datetime import date
from decimal import Decimal

from django.db.models import Q, Sum
from django.db.models.functions import TruncMonth

from apps.transactions.models import Transaction
from apps.transactions.selectors import totals
from apps.wallets.models import Wallet

from .selectors import ZERO, next_month_start, previous_month_start, wallet_summaries

MONTHS_PT = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MONTHS_BACK = 6
TOP_CATEGORIES = 7


def month_range(end, count=MONTHS_BACK):
    """Primeiros dias dos últimos `count` meses, em ordem crescente."""
    months = [end]
    for _ in range(count - 1):
        months.append(previous_month_start(months[-1]))
    return months[::-1]


def month_label(d):
    return f"{MONTHS_PT[d.month - 1]}/{d.year % 100:02d}"


def monthly_totals(queryset, months):
    """{primeiro dia do mês: (receitas, despesas)} para os meses informados."""
    rows = (
        queryset.filter(date__gte=months[0], date__lt=next_month_start(months[-1]))
        .annotate(m=TruncMonth("date"))
        .values("m")
        .annotate(
            income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
            expense=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
        )
        .order_by("m")
    )
    return {
        date(r["m"].year, r["m"].month, 1): (r["income"] or ZERO, r["expense"] or ZERO)
        for r in rows
    }


def category_breakdown(user, tx_type, month_start):
    rows = (
        Transaction.objects.filter(
            user=user,
            type=tx_type,
            date__gte=month_start,
            date__lt=next_month_start(month_start),
        )
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    labels = [r["category__name"] for r in rows]
    values = [float(r["total"]) for r in rows]
    if len(labels) > TOP_CATEGORIES:
        others = sum(values[TOP_CATEGORIES:])
        labels = labels[:TOP_CATEGORIES] + ["Outras"]
        values = values[:TOP_CATEGORIES] + [others]
    return {"labels": labels, "values": values}


def build_charts(user, month_start):
    months = month_range(month_start)
    labels = [month_label(m) for m in months]

    # 1. Receitas x despesas (todas as carteiras, igual aos cards)
    all_tx = Transaction.objects.filter(user=user)
    monthly = monthly_totals(all_tx, months)
    income_series = [float(monthly.get(m, (ZERO, ZERO))[0]) for m in months]
    expense_series = [float(monthly.get(m, (ZERO, ZERO))[1]) for m in months]

    # 2. Evolução do saldo (carteiras ativas, igual ao saldo total)
    initial = (
        Wallet.objects.filter(user=user, is_active=True).aggregate(t=Sum("initial_balance"))["t"]
        or ZERO
    )
    active_tx = Transaction.objects.filter(user=user, wallet__is_active=True)
    running = initial + totals(active_tx.filter(date__lt=months[0]))["balance"]
    active_monthly = monthly_totals(active_tx, months)
    balance_series = []
    for m in months:
        inc, exp = active_monthly.get(m, (ZERO, ZERO))
        running = running + inc - exp
        balance_series.append(float(running))

    # 5. Distribuição entre carteiras (só saldos positivos)
    wallets = [w for w in wallet_summaries(user) if w.balance > Decimal("0")]

    return {
        "monthly": {"labels": labels, "income": income_series, "expense": expense_series},
        "balance": {"labels": labels, "values": balance_series},
        "expense_categories": category_breakdown(user, Transaction.Type.EXPENSE, month_start),
        "income_categories": category_breakdown(user, Transaction.Type.INCOME, month_start),
        "wallets": {
            "labels": [w.name for w in wallets],
            "values": [float(w.balance) for w in wallets],
        },
    }