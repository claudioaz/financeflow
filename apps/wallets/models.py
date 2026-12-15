from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Wallet(models.Model):
    """Conta financeira do usuário (banco, dinheiro, carteira digital...)."""

    class Type(models.TextChoices):
        CHECKING = "checking", "Conta corrente"
        SAVINGS = "savings", "Poupança"
        CASH = "cash", "Dinheiro"
        DIGITAL = "digital", "Carteira digital"
        INVESTMENT = "investment", "Investimento"
        OTHER = "other", "Outro"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="wallets",
        verbose_name="usuário",
    )
    name = models.CharField("nome", max_length=60)
    type = models.CharField("tipo", max_length=12, choices=Type.choices)
    initial_balance = models.DecimalField(
        "saldo inicial", max_digits=14, decimal_places=2, default=Decimal("0.00")
    )
    is_active = models.BooleanField("ativa", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "carteira"
        verbose_name_plural = "carteiras"
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "user",
                name="uniq_wallet_user_name_ci",
            ),
        ]

    def __str__(self):
        return self.name

    @property
    def current_balance(self):
        """Saldo atual = saldo inicial + receitas - despesas.

        Calculado no banco a cada consulta (nunca gravado), então editar
        ou excluir uma transação atualiza o saldo automaticamente.
        """
        from django.db.models import Q, Sum

        totals = self.transactions.aggregate(
            income=Sum("amount", filter=Q(type="income")),
            expense=Sum("amount", filter=Q(type="expense")),
        )
        income = totals["income"] or Decimal("0.00")
        expense = totals["expense"] or Decimal("0.00")
        return self.initial_balance + income - expense