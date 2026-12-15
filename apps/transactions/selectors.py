from decimal import Decimal

from django.db.models import Q, Sum

from .models import Transaction


def user_transactions(user):
    """Todas as transações do usuário, já com carteira e categoria carregadas."""
    return Transaction.objects.filter(user=user).select_related("wallet", "category")


def filter_transactions(queryset, filters):
    """Aplica os filtros validados do TransactionFilterForm."""
    if q := filters.get("q"):
        queryset = queryset.filter(description__icontains=q)
    if tx_type := filters.get("type"):
        queryset = queryset.filter(type=tx_type)
    if category := filters.get("category"):
        queryset = queryset.filter(category=category)
    if wallet := filters.get("wallet"):
        queryset = queryset.filter(wallet=wallet)
    if date_from := filters.get("date_from"):
        queryset = queryset.filter(date__gte=date_from)
    if date_to := filters.get("date_to"):
        queryset = queryset.filter(date__lte=date_to)
    return queryset


def totals(queryset):
    """Soma de receitas e despesas do queryset informado."""
    result = queryset.aggregate(
        income=Sum("amount", filter=Q(type=Transaction.Type.INCOME)),
        expense=Sum("amount", filter=Q(type=Transaction.Type.EXPENSE)),
    )
    income = result["income"] or Decimal("0.00")
    expense = result["expense"] or Decimal("0.00")
    return {"income": income, "expense": expense, "balance": income - expense}