from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Transaction(models.Model):
    """Receita ou despesa registrada em uma carteira."""

    class Type(models.TextChoices):
        INCOME = "income", "Receita"
        EXPENSE = "expense", "Despesa"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
        verbose_name="usuário",
    )
    wallet = models.ForeignKey(
        "wallets.Wallet",
        on_delete=models.PROTECT,
        related_name="transactions",
        verbose_name="carteira",
    )
    category = models.ForeignKey(
        "categories.Category",
        on_delete=models.PROTECT,
        related_name="transactions",
        verbose_name="categoria",
    )
    description = models.CharField("descrição", max_length=120)
    amount = models.DecimalField(
        "valor",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    type = models.CharField("tipo", max_length=7, choices=Type.choices)
    date = models.DateField("data", default=timezone.localdate)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "transação"
        verbose_name_plural = "transações"
        ordering = ["-date", "-id"]
        indexes = [
            models.Index(fields=["user", "-date"]),
            models.Index(fields=["wallet", "type"]),
        ]

    def __str__(self):
        return f"{self.description} ({self.amount})"

    def clean(self):
        """Garante consistência entre tipo, categoria, carteira e usuário."""
        errors = {}
        if self.category_id and self.type and self.category.type != self.type:
            errors["category"] = "O tipo da categoria não corresponde ao tipo da transação."
        if self.category_id and self.category.user_id != self.user_id:
            errors["category"] = "Categoria inválida."
        if self.wallet_id and self.wallet.user_id != self.user_id:
            errors["wallet"] = "Carteira inválida."
        if errors:
            raise ValidationError(errors)