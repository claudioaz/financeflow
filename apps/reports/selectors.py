from datetime import date, timedelta
from decimal import Decimal

from django.db.models import Count, Q, Sum

from apps.dashboard.charts import month_label, monthly_totals
from apps.dashboard.selectors import (
    ZERO,
    comparison,
    next_month_start,
    previous_month_start,
)
from apps.transactions.models import Transaction
from apps.transactions.selectors import totals
from apps.wallets.models import Wallet

MAX_MONTHS = 36


# ---------------------------------------------------------------------------
# Períodos
# ---------------------------------------------------------------------------
def default_period(today):
    return today.replace(day=1), today


def resolve_period(cleaned, today):
    """Período escolhido, ou o padrão (mês atual até hoje)."""
    start = cleaned.get("date_from")
    end = cleaned.get("date_to")
    default_start, default_end = default_period(today)
    start = start or default_start
    end = end or default_end
    if start > end:
        start, end = default_start, default_end
    return start, end


def previous_period(start, end):
    """Período imediatamente anterior, com a mesma duração."""
    length = (end - start).days + 1
    prev_end = start - timedelta(days=1)
    prev_start = prev_end - timedelta(days=length - 1)
    return prev_start, prev_end


def shortcuts(today):
    """Atalhos de período (rótulo, início, fim) em ISO."""
    first = today.replace(day=1)
    prev_first = previous_month_start(first)
    three = first
    for _ in range(2):
        three = previous_month_start(three)
    twelve = first
    for _ in range(11):
        twelve = previous_month_start(twelve)
    items = [
        ("Mês atual", first, today),
        ("Mês anterior", prev_first, first - timedelta(days=1)),
        ("Últimos 3 meses", three, today),
        ("Últimos 12 meses", twelve, today),
        ("Ano atual", date(today.year, 1, 1), today),
    ]
    return [{"label": l, "start": s.isoformat(), "end": e.isoformat()} for l, s, e in items]


def months_between(start, end):
    """Primeiros dias dos meses que o período toca (limitado a MAX_MONTHS)."""
    months = []
    current = start.replace(day=1)
    last = end.replace(day=1)
    while current <= last and len(months) < MAX_MONTHS:
        months.append(current)
        current = next_month_start(current)
    return months


# ---------------------------------------------------------------------------
# Consultas
# ---------------------------------------------------------------------------
def base_queryset(user, wallet=None):
    qs = Transaction.objects.filter(user=user)
    if wallet:
        qs = qs.filter(wallet=wallet)
    return qs


def in_period(qs, start, end):
    return qs.filter(date__gte=start, date__lte=end)


def category_table(qs, tx_type):
    """Linhas {name, total, count, pct} ordenadas pelo maior valor."""
    rows = list(
        qs.filter(type=tx_type)
        .values("category__name")
        .annotate(total=Sum("amount"), count=Count("id"))
        .order_by("-total")
    )
    grand = sum((r["total"] for r in rows), ZERO)
    return [
        {
            "name": r["category__name"],
            "total": r["total"],
            "count": r["count"],
            "pct": (r["total"] / grand * 100) if grand else Decimal("0"),
        }
        for r in rows
    ]


def wallet_movements(qs):
    """Receitas, despesas e resultado por carteira, dentro do queryset."""
    rows = (
        qs.values("wallet__name")
        .annotate(
            income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
            expense=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
            count=Count("id"),
        )
        .order_by("wallet__name")
    )
    result = []
    for r in rows:
        income, expense = r["income"] or ZERO, r["expense"] or ZERO
        result.append(
            {
                "name": r["wallet__name"],
                "income": income,
                "expense": expense,
                "result": income - expense,
                "count": r["count"],
            }
        )
    return result


def monthly_table(qs, months):
    """Tabela mês a mês com variação das despesas em relação ao mês anterior."""
    data = monthly_totals(qs, months)
    rows, previous_expense = [], None
    for m in months:
        income, expense = data.get(m, (ZERO, ZERO))
        change = None
        if previous_expense:
            change = (expense - previous_expense) / previous_expense * 100
        rows.append(
            {
                "label": month_label(m),
                "income": income,
                "expense": expense,
                "result": income - expense,
                "expense_change": change,
            }
        )
        previous_expense = expense
    return rows


def balance_evolution(user, wallet, months):
    """Saldo acumulado ao fim de cada mês (carteiras ativas, ou a escolhida)."""
    wallets = Wallet.objects.filter(user=user, is_active=True)
    tx = Transaction.objects.filter(user=user, wallet__is_active=True)
    if wallet:
        wallets = wallets.filter(pk=wallet.pk)
        tx = tx.filter(wallet=wallet)
    initial = wallets.aggregate(t=Sum("initial_balance"))["t"] or ZERO
    running = initial + totals(tx.filter(date__lt=months[0]))["balance"]
    data = monthly_totals(tx, months)
    values = []
    for m in months:
        income, expense = data.get(m, (ZERO, ZERO))
        running = running + income - expense
        values.append(float(running))
    return values


def build_analysis(current, previous, expense_categories, start, end):
    """Indicadores de análise do período."""
    income, expense = current["income"], current["expense"]
    days = (end - start).days + 1
    top = expense_categories[0] if expense_categories else None
    return {
        "top_category": top,
        "expense_cmp": comparison(expense, previous["expense"], higher_is_better=False),
        "income_cmp": comparison(income, previous["income"], higher_is_better=True),
        "committed_pct": (expense / income * 100) if income > 0 else None,
        "savings_rate": ((income - expense) / income * 100) if income > 0 else None,
        "daily_expense": expense / days if days else ZERO,
        "days": days,
    }


def build_report(user, start, end, wallet=None, full_history=False):
    base = base_queryset(user, wallet)
    current_qs = in_period(base, start, end)
    prev_start, prev_end = previous_period(start, end)
    previous_qs = in_period(base, prev_start, prev_end)

    current = totals(current_qs)
    previous = totals(previous_qs)
    months = months_between(start, end)

    expense_categories = category_table(current_qs, Transaction.Type.EXPENSE)
    income_categories = category_table(current_qs, Transaction.Type.INCOME)
    monthly_rows = monthly_table(base, months)

    return {
        "start": start,
        "end": end,
        "prev_start": prev_start,
        "prev_end": prev_end,
        "truncated": len(months) == MAX_MONTHS and months[-1] < end.replace(day=1),
        "current": current,
        "previous": previous,
        "analysis": build_analysis(current, previous, expense_categories, start, end),
        "expense_categories": expense_categories,
        "income_categories": income_categories,
        "wallet_rows": wallet_movements(current_qs),
        "monthly_rows": monthly_rows,
        "history": (
            list(current_qs.select_related("wallet", "category"))
            if full_history
            else list(current_qs.select_related("wallet", "category")[:50])
        ),
        "history_total": current_qs.count(),
        "chart": {
            "labels": [r["label"] for r in monthly_rows],
            "income": [float(r["income"]) for r in monthly_rows],
            "expense": [float(r["expense"]) for r in monthly_rows],
            "balance": balance_evolution(user, wallet, months),
            "expense_categories": {
                "labels": [c["name"] for c in expense_categories],
                "values": [float(c["total"]) for c in expense_categories],
            },
        },
    }