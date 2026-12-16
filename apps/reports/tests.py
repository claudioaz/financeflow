from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.categories.models import Category
from apps.reports.selectors import build_report, previous_period, resolve_period
from apps.transactions.models import Transaction
from apps.wallets.models import Wallet

User = get_user_model()


class PeriodTests(SimpleTestCase):
    def test_previous_period_has_same_length(self):
        start, end = date(2026, 12, 1), date(2026, 12, 10)  # 10 dias
        prev_start, prev_end = previous_period(start, end)
        self.assertEqual(prev_end, date(2026, 11, 30))
        self.assertEqual(prev_start, date(2026, 11, 21))

    def test_resolve_defaults_and_swapped_range(self):
        today = date(2026, 12, 16)
        self.assertEqual(resolve_period({}, today), (date(2026, 12, 1), today))
        swapped = {"date_from": date(2026, 12, 10), "date_to": date(2026, 12, 1)}
        self.assertEqual(resolve_period(swapped, today), (date(2026, 12, 1), today))


class ReportTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.w1 = Wallet.objects.create(user=self.user, name="Nubank", type="checking", initial_balance=Decimal("1000"))
        self.w2 = Wallet.objects.create(user=self.user, name="Dinheiro", type="cash")
        self.inc = Category.objects.get(user=self.user, name="Salário")
        self.food = Category.objects.get(user=self.user, name="Alimentação")
        self.transport = Category.objects.get(user=self.user, name="Transporte")

    def _tx(self, wallet, cat, tx_type, amount, day, desc="x"):
        Transaction.objects.create(user=self.user, wallet=wallet, category=cat,
            description=desc, amount=Decimal(amount), type=tx_type, date=day)

    def test_analysis_numbers(self):
        self._tx(self.w1, self.inc, "income", "3000", date(2026, 12, 5))
        self._tx(self.w1, self.food, "expense", "600", date(2026, 12, 6))
        self._tx(self.w1, self.transport, "expense", "150", date(2026, 12, 7))
        report = build_report(self.user, date(2026, 12, 1), date(2026, 12, 31))
        a = report["analysis"]
        self.assertEqual(a["top_category"]["name"], "Alimentação")
        self.assertEqual(a["committed_pct"], Decimal("25"))
        self.assertEqual(a["savings_rate"], Decimal("75"))
        self.assertEqual(sum(c["total"] for c in report["expense_categories"]), report["current"]["expense"])

    def test_wallet_filter(self):
        self._tx(self.w1, self.food, "expense", "100", date(2026, 12, 5))
        self._tx(self.w2, self.food, "expense", "40", date(2026, 12, 5))
        report = build_report(self.user, date(2026, 12, 1), date(2026, 12, 31), wallet=self.w2)
        self.assertEqual(report["current"]["expense"], Decimal("40"))

    def test_empty_period_has_no_division_errors(self):
        report = build_report(self.user, date(2026, 1, 1), date(2026, 1, 31))
        self.assertIsNone(report["analysis"]["committed_pct"])
        self.assertIsNone(report["analysis"]["top_category"])

    def test_history_limited_on_screen_but_full_on_export(self):
        for i in range(60):
            self._tx(self.w1, self.food, "expense", "1", date(2026, 12, 5), desc=f"t{i}")
        screen = build_report(self.user, date(2026, 12, 1), date(2026, 12, 31))
        full = build_report(self.user, date(2026, 12, 1), date(2026, 12, 31), full_history=True)
        self.assertEqual(len(screen["history"]), 50)
        self.assertEqual(len(full["history"]), 60)
        self.assertEqual(screen["history_total"], 60)

    def test_monthly_variation(self):
        self._tx(self.w1, self.food, "expense", "100", date(2026, 11, 5))
        self._tx(self.w1, self.food, "expense", "150", date(2026, 12, 5))
        report = build_report(self.user, date(2026, 11, 1), date(2026, 12, 31))
        self.assertIsNone(report["monthly_rows"][0]["expense_change"])
        self.assertEqual(report["monthly_rows"][1]["expense_change"], Decimal("50"))


class ReportViewTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.b = User.objects.create_user("b@test.com", "senha-forte-123", first_name="B")
        self.wallet_a = Wallet.objects.create(user=self.a, name="Secreta", type="cash")
        cat = Category.objects.get(user=self.a, name="Alimentação")
        Transaction.objects.create(user=self.a, wallet=self.wallet_a, category=cat,
            description="=1+1", amount=Decimal("10"), type="expense", date=date(2026, 12, 5))

    def test_exports_require_login(self):
        for name in ("export_xlsx", "export_pdf"):
            self.assertEqual(self.client.get(reverse(f"reports:{name}")).status_code, 302)

    def test_exports_work_and_have_correct_type(self):
        self.client.force_login(self.a)
        params = {"date_from": "2026-12-01", "date_to": "2026-12-31"}
        xlsx = self.client.get(reverse("reports:export_xlsx"), params)
        pdf = self.client.get(reverse("reports:export_pdf"), params)
        self.assertEqual(xlsx.status_code, 200)
        self.assertTrue(xlsx.content.startswith(b"PK"))   # .xlsx é um zip
        self.assertEqual(pdf.status_code, 200)
        self.assertTrue(pdf.content.startswith(b"%PDF"))

    def test_formula_text_is_neutralised_in_excel(self):
        from io import BytesIO
        from openpyxl import load_workbook
        self.client.force_login(self.a)
        response = self.client.get(reverse("reports:export_xlsx"), {"date_from": "2026-12-01", "date_to": "2026-12-31"})
        sheet = load_workbook(BytesIO(response.content))["Histórico"]
        self.assertEqual(sheet["B2"].value, "'=1+1")

    def test_other_users_wallet_id_does_not_leak(self):
        self.client.force_login(self.b)
        response = self.client.get(reverse("reports:overview"), {"wallet": self.wallet_a.pk})
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Secreta")