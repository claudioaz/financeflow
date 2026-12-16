from datetime import date
from decimal import Decimal

from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce

from apps.transactions.models import Transaction
from apps.transactions.selectors import totals, user_transactions
from apps.wallets.models import Wallet

ZERO = Decimal("0.00")
MONEY = DecimalField(max_digits=14, decimal_places=2)


# ---------------------------------------------------------------------------
# Meses
# ---------------------------------------------------------------------------
def parse_month(value, today):
    """Converte 'AAAA-MM' no primeiro dia do mês. Valor inválido = mês atual."""
    try:
        year_str, month_str = (value or "").split("-")
        year, month = int(year_str), int(month_str)
        if not (2000 <= year <= 2100 and 1 <= month <= 12):
            raise ValueError
        return date(year, month, 1)
    except ValueError:
        return today.replace(day=1)


def next_month_start(d):
    return date(d.year + 1, 1, 1) if d.month == 12 else date(d.year, d.month + 1, 1)


def previous_month_start(d):
    return date(d.year - 1, 12, 1) if d.month == 1 else date(d.year, d.month - 1, 1)


# ---------------------------------------------------------------------------
# Cálculos
# ---------------------------------------------------------------------------
def variation(current, previous):
    """Variação percentual. Devolve None quando o mês anterior é zero."""
    if previous == 0:
        return None
    return (current - previous) / abs(previous) * 100


def comparison(current, previous, higher_is_better=True):
    """Resumo da comparação com o mês anterior, pronto para o template."""
    pct = variation(current, previous)
    if pct is None:
        return {"direction": None, "pct": None, "tone": "neutral", "previous": previous}
    if pct == 0:
        return {"direction": "flat", "pct": Decimal("0"), "tone": "neutral", "previous": previous}
    is_up = pct > 0
    tone = "good" if is_up == higher_is_better else "bad"
    return {
        "direction": "up" if is_up else "down",
        "pct": abs(pct),
        "tone": tone,
        "previous": previous,
    }


def total_balance(user):
    """Saldo total das carteiras ativas (mesmo critério da tela de Carteiras)."""
    initial = (
        Wallet.objects.filter(user=user, is_active=True).aggregate(t=Sum("initial_balance"))["t"]
        or ZERO
    )
    movements = totals(Transaction.objects.filter(user=user, wallet__is_active=True))
    return initial + movements["balance"]


def wallet_summaries(user):
    """Carteiras ativas com saldo atual, em uma única consulta."""
    wallets = Wallet.objects.filter(user=user, is_active=True).annotate(
        income_sum=Coalesce(
            Sum("transactions__amount", filter=Q(transactions__type=Transaction.Type.INCOME)),
            Value(ZERO),
            output_field=MONEY,
        ),
        expense_sum=Coalesce(
            Sum("transactions__amount", filter=Q(transactions__type=Transaction.Type.EXPENSE)),
            Value(ZERO),
            output_field=MONEY,
        ),
    )
    summaries = []
    for wallet in wallets:
        wallet.balance = wallet.initial_balance + wallet.income_sum - wallet.expense_sum
        summaries.append(wallet)
    return summaries


def build_dashboard(user, month_start, today):
    """Monta todos os dados exibidos na página inicial."""
    month_end = next_month_start(month_start)
    prev_start = previous_month_start(month_start)
    current_month_start = today.replace(day=1)

    base = user_transactions(user)
    current = totals(base.filter(date__gte=month_start, date__lt=month_end))
    previous = totals(base.filter(date__gte=prev_start, date__lt=month_start))

    income, expense, savings = current["income"], current["expense"], current["balance"]
    savings_rate = (savings / income * 100) if income > 0 else None

    return {
        "month_start": month_start,
        "is_current_month": month_start == current_month_start,
        "prev_month": f"{prev_start:%Y-%m}",
        "next_month": f"{month_end:%Y-%m}" if month_end <= current_month_start else None,
        "total_balance": total_balance(user),
        "income": income,
        "expense": expense,
        "savings": savings,
        "savings_rate": savings_rate,
        "income_cmp": comparison(income, previous["income"], higher_is_better=True),
        "expense_cmp": comparison(expense, previous["expense"], higher_is_better=False),
        "savings_cmp": comparison(savings, previous["balance"], higher_is_better=True),
        "latest_transactions": list(base[:5]),
        "wallets": wallet_summaries(user),
    }