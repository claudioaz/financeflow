from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.categories.models import Category
from apps.dashboard.selectors import build_dashboard, comparison, parse_month, variation
from apps.transactions.models import Transaction
from apps.wallets.models import Wallet

User = get_user_model()


class HelperTests(SimpleTestCase):
    def test_parse_month(self):
        today = date(2026, 12, 16)
        self.assertEqual(parse_month("2026-05", today), date(2026, 5, 1))
        for bad in ("abc", "2026-13", "", None, "1900-01", "2026"):
            self.assertEqual(parse_month(bad, today), date(2026, 12, 1), bad)

    def test_variation_with_zero_previous(self):
        self.assertIsNone(variation(Decimal("10"), Decimal("0")))

    def test_comparison_tone(self):
        up_expense = comparison(Decimal("150"), Decimal("100"), higher_is_better=False)
        self.assertEqual((up_expense["direction"], up_expense["tone"]), ("up", "bad"))
        up_income = comparison(Decimal("150"), Decimal("100"), higher_is_better=True)
        self.assertEqual(up_income["tone"], "good")
        self.assertEqual(up_income["pct"], Decimal("50"))


class DashboardTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.wallet = Wallet.objects.create(user=self.user, name="Nubank", type="checking", initial_balance=Decimal("1000"))
        self.inc = Category.objects.get(user=self.user, name="Salário")
        self.exp = Category.objects.get(user=self.user, name="Alimentação")

    def _tx(self, amount, cat, tx_type, day):
        Transaction.objects.create(user=self.user, wallet=self.wallet, category=cat,
            description="x", amount=Decimal(amount), type=tx_type, date=day)

    def test_kpis_and_comparison(self):
        self._tx("2000", self.inc, "income", date(2026, 11, 10))
        self._tx("500", self.exp, "expense", date(2026, 11, 12))
        self._tx("3000", self.inc, "income", date(2026, 12, 5))
        self._tx("750", self.exp, "expense", date(2026, 12, 6))

        data = build_dashboard(self.user, date(2026, 12, 1), date(2026, 12, 16))
        self.assertEqual(data["income"], Decimal("3000"))
        self.assertEqual(data["expense"], Decimal("750"))
        self.assertEqual(data["savings"], Decimal("2250"))
        self.assertEqual(data["savings_rate"], Decimal("75"))
        self.assertEqual(data["total_balance"], Decimal("4750"))  # 1000 + 5000 - 1250
        self.assertEqual(data["income_cmp"]["pct"], Decimal("50"))
        self.assertEqual(data["expense_cmp"]["tone"], "bad")

    def test_total_balance_matches_wallet_page_and_ignores_inactive(self):
        self._tx("100", self.inc, "income", date(2026, 12, 5))
        other = Wallet.objects.create(user=self.user, name="Velha", type="cash", initial_balance=Decimal("500"), is_active=False)
        data = build_dashboard(self.user, date(2026, 12, 1), date(2026, 12, 16))
        self.assertEqual(data["total_balance"], self.wallet.current_balance)
        self.assertNotIn(other, data["wallets"])

    def test_empty_account_does_not_crash(self):
        empty = User.objects.create_user("c@test.com", "senha-forte-123", first_name="C")
        data = build_dashboard(empty, date(2026, 12, 1), date(2026, 12, 16))
        self.assertEqual(data["income"], Decimal("0"))
        self.assertIsNone(data["savings_rate"])
        self.assertIsNone(data["income_cmp"]["direction"])

    def test_isolation(self):
        self._tx("999", self.inc, "income", date(2026, 12, 5))
        other = User.objects.create_user("b@test.com", "senha-forte-123", first_name="B")
        data = build_dashboard(other, date(2026, 12, 1), date(2026, 12, 16))
        self.assertEqual(data["income"], Decimal("0"))
        self.assertEqual(data["latest_transactions"], [])

    def test_page_renders_with_invalid_month(self):
        self.client.force_login(self.user)
        for query in ("", "?mes=abc", "?mes=2026-13"):
            self.assertEqual(self.client.get(reverse("dashboard:home") + query).status_code, 200)

    def test_dashboard_query_count_is_constant(self):
        from django.db import connection
        from django.test.utils import CaptureQueriesContext

        self.client.force_login(self.user)
        self._tx("10", self.exp, "expense", date(2026, 12, 5))
        with CaptureQueriesContext(connection) as few:
            self.client.get(reverse("dashboard:home"))
        for i in range(10):
            Wallet.objects.create(user=self.user, name=f"X{i}", type="cash")
            self._tx("10", self.exp, "expense", date(2026, 12, 5))
        with CaptureQueriesContext(connection) as many:
            self.client.get(reverse("dashboard:home"))
        self.assertEqual(len(few), len(many))