from decimal import Decimal

from django.db.models import DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce

from .models import Wallet

MONEY = DecimalField(max_digits=14, decimal_places=2)
ZERO = Decimal("0.00")


def wallets_with_balance(user):
    """Todas as carteiras do usuário com o saldo atual calculado em UMA consulta.

    Cada carteira recebe o atributo `balance`.
    """
    wallets = Wallet.objects.filter(user=user).annotate(
        income_sum=Coalesce(
            Sum("transactions__amount", filter=Q(transactions__type="income")),
            Value(ZERO),
            output_field=MONEY,
        ),
        expense_sum=Coalesce(
            Sum("transactions__amount", filter=Q(transactions__type="expense")),
            Value(ZERO),
            output_field=MONEY,
        ),
    )
    result = []
    for wallet in wallets:
        wallet.balance = wallet.initial_balance + wallet.income_sum - wallet.expense_sum
        result.append(wallet)
    return result