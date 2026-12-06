from django.conf import settings
from django.db import models
from django.db.models.functions import Lower


class Category(models.Model):
    """Categoria de receita ou despesa, pertencente a um usuário."""

    class Type(models.TextChoices):
        INCOME = "income", "Receita"
        EXPENSE = "expense", "Despesa"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
        verbose_name="usuário",
    )
    name = models.CharField("nome", max_length=60)
    type = models.CharField("tipo", max_length=7, choices=Type.choices)
    is_active = models.BooleanField("ativa", default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "categoria"
        verbose_name_plural = "categorias"
        ordering = ["type", "name"]
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "user",
                "type",
                name="uniq_category_user_type_name_ci",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"