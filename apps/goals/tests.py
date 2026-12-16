from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.goals.models import Contribution, Goal
from apps.goals.services import sync_status

User = get_user_model()


class GoalTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.other = User.objects.create_user("b@test.com", "senha-forte-123", first_name="B")
        today = timezone.localdate()
        self.goal = Goal.objects.create(
            user=self.user, name="Notebook", target_amount=Decimal("1000.00"),
            start_date=today, deadline=today + timedelta(days=90),
        )

    def _contribute(self, amount):
        Contribution.objects.create(goal=self.goal, amount=Decimal(amount))
        sync_status(self.goal)

    def test_progress_numbers(self):
        self._contribute("250.00")
        self.assertEqual(self.goal.accumulated, Decimal("250.00"))
        self.assertEqual(self.goal.remaining, Decimal("750.00"))
        self.assertEqual(self.goal.percent, Decimal("25"))
        self.assertEqual(self.goal.bar_width, 25)

    def test_auto_complete_and_reopen(self):
        self._contribute("1000.00")
        self.assertEqual(self.goal.status, Goal.Status.COMPLETED)
        Contribution.objects.get().delete()
        sync_status(self.goal)
        self.assertEqual(self.goal.status, Goal.Status.ACTIVE)

    def test_over_contribution_caps_bar_but_not_percent(self):
        self._contribute("1500.00")
        self.assertEqual(self.goal.bar_width, 100)
        self.assertEqual(self.goal.percent, Decimal("150"))
        self.assertEqual(self.goal.remaining, Decimal("0.00"))

    def test_cancelled_goal_not_changed_by_sync(self):
        self.goal.status = Goal.Status.CANCELLED
        self.goal.save()
        Contribution.objects.create(goal=self.goal, amount=Decimal("2000"))
        sync_status(self.goal)
        self.assertEqual(self.goal.status, Goal.Status.CANCELLED)

    def test_deadline_before_start_rejected_by_database(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Goal.objects.create(user=self.user, name="X", target_amount=Decimal("10"),
                                start_date=date(2026, 12, 10), deadline=date(2026, 12, 1))

    def test_contribution_rejected_when_not_active(self):
        self.goal.status = Goal.Status.CANCELLED
        self.goal.save()
        self.client.force_login(self.user)
        self.client.post(reverse("goals:goal_detail", args=[self.goal.pk]), {"amount": "10", "date": "2026-12-10"})
        self.assertEqual(Contribution.objects.count(), 0)

    def test_invalid_contribution_amounts(self):
        self.client.force_login(self.user)
        for value in ("0", "-10"):
            self.client.post(reverse("goals:goal_detail", args=[self.goal.pk]), {"amount": value, "date": "2026-12-10"})
        self.assertEqual(Contribution.objects.count(), 0)

    def test_isolation(self):
        contribution = Contribution.objects.create(goal=self.goal, amount=Decimal("10"))
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("goals:goal_detail", args=[self.goal.pk])).status_code, 404)
        response = self.client.post(reverse("goals:contribution_delete", args=[contribution.pk]))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Contribution.objects.filter(pk=contribution.pk).exists())

    def test_contribution_delete_requires_post(self):
        contribution = Contribution.objects.create(goal=self.goal, amount=Decimal("10"))
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("goals:contribution_delete", args=[contribution.pk])).status_code, 405)