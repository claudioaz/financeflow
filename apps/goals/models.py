from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q, Sum
from django.utils import timezone

ZERO = Decimal("0.00")


class Goal(models.Model):
    """Meta financeira com valor desejado e prazo."""

    class Status(models.TextChoices):
        ACTIVE = "active", "Em andamento"
        COMPLETED = "completed", "Concluída"
        CANCELLED = "cancelled", "Cancelada"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="goals",
        verbose_name="usuário",
    )
    name = models.CharField("nome", max_length=80)
    description = models.TextField("descrição", blank=True)
    target_amount = models.DecimalField(
        "valor desejado",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    start_date = models.DateField("data de início", default=timezone.localdate)
    deadline = models.DateField("prazo final")
    status = models.CharField(
        "status", max_length=10, choices=Status.choices, default=Status.ACTIVE
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "meta"
        verbose_name_plural = "metas"
        ordering = ["deadline", "name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(deadline__gte=F("start_date")),
                name="goal_deadline_after_start",
            ),
        ]

    def __str__(self):
        return self.name

    def clean(self):
        if self.start_date and self.deadline and self.deadline < self.start_date:
            raise ValidationError(
                {"deadline": "O prazo final não pode ser anterior à data de início."}
            )

    # --- valores calculados -------------------------------------------------
    @property
    def accumulated(self):
        """Soma das contribuições. Usa a anotação da lista quando existe."""
        if "total_contributed" in self.__dict__:
            return self.total_contributed
        return self.contributions.aggregate(t=Sum("amount"))["t"] or ZERO

    @property
    def remaining(self):
        return max(self.target_amount - self.accumulated, ZERO)

    @property
    def percent(self):
        return self.accumulated / self.target_amount * 100

    @property
    def bar_width(self):
        """Largura inteira (0-100) da barra de progresso."""
        return int(min(self.percent, 100))

    @property
    def days_left(self):
        return (self.deadline - timezone.localdate()).days

    @property
    def is_overdue(self):
        return self.status == self.Status.ACTIVE and self.days_left < 0


class Contribution(models.Model):
    """Valor guardado para uma meta."""

    goal = models.ForeignKey(
        Goal,
        on_delete=models.CASCADE,
        related_name="contributions",
        verbose_name="meta",
    )
    amount = models.DecimalField(
        "valor",
        max_digits=14,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    date = models.DateField("data", default=timezone.localdate)
    note = models.CharField("observação", max_length=120, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "contribuição"
        verbose_name_plural = "contribuições"
        ordering = ["-date", "-id"]

    def __str__(self):
        return f"{self.goal.name}: {self.amount}"