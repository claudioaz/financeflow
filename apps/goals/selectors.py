from decimal import Decimal

from django.db.models import DecimalField, Sum, Value
from django.db.models.functions import Coalesce

from .models import Goal

MONEY = DecimalField(max_digits=14, decimal_places=2)


def user_goals(user):
    """Metas do usuário já com o total contribuído (uma única consulta)."""
    return Goal.objects.filter(user=user).annotate(
        total_contributed=Coalesce(
            Sum("contributions__amount"), Value(Decimal("0.00")), output_field=MONEY
        )
    )