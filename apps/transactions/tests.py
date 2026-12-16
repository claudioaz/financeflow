from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.categories.models import Category
from apps.transactions.models import Transaction
from apps.wallets.models import Wallet
from django.db import connection
from django.test.utils import CaptureQueriesContext

User = get_user_model()


class TransactionFlowTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.other = User.objects.create_user("b@test.com", "senha-forte-123", first_name="B")
        self.wallet = Wallet.objects.create(user=self.user, name="Nubank", type="checking")
        self.other_wallet = Wallet.objects.create(user=self.other, name="Outra", type="cash")
        self.income_cat = Category.objects.get(user=self.user, name="Salário")
        self.expense_cat = Category.objects.get(user=self.user, name="Alimentação")
        self.client.force_login(self.user)

    def _payload(self, **overrides):
        data = {
            "type": "expense", "description": "Mercado", "amount": "50.00",
            "category": self.expense_cat.pk, "wallet": self.wallet.pk, "date": "2026-12-10",
        }
        data.update(overrides)
        return data

    def test_create_transaction(self):
        response = self.client.post(reverse("transactions:transaction_create"), self._payload())
        self.assertEqual(response.status_code, 302)
        tx = Transaction.objects.get()
        self.assertEqual(tx.user, self.user)
        self.assertEqual(tx.amount, Decimal("50.00"))

    def test_category_type_must_match(self):
        response = self.client.post(
            reverse("transactions:transaction_create"),
            self._payload(type="expense", category=self.income_cat.pk),
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_rejects_zero_and_negative_amount(self):
        for value in ("0", "-5"):
            self.client.post(reverse("transactions:transaction_create"), self._payload(amount=value))
        self.assertEqual(Transaction.objects.count(), 0)

    def test_cannot_use_other_users_wallet(self):
        self.client.post(
            reverse("transactions:transaction_create"), self._payload(wallet=self.other_wallet.pk)
        )
        self.assertEqual(Transaction.objects.count(), 0)

    def test_inactive_wallet_not_offered(self):
        self.wallet.is_active = False
        self.wallet.save()
        response = self.client.post(reverse("transactions:transaction_create"), self._payload())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Transaction.objects.count(), 0)

    def test_other_user_cannot_edit_or_delete(self):
        tx = Transaction.objects.create(
            user=self.user, wallet=self.wallet, category=self.expense_cat,
            description="x", amount=Decimal("1"), type="expense",
        )
        self.client.force_login(self.other)
        for name in ("transaction_update", "transaction_delete"):
            self.assertEqual(self.client.get(reverse(f"transactions:{name}", args=[tx.pk])).status_code, 404)
        self.client.post(reverse("transactions:transaction_delete", args=[tx.pk]))
        self.assertTrue(Transaction.objects.filter(pk=tx.pk).exists())

    def test_filters(self):
        Transaction.objects.create(user=self.user, wallet=self.wallet, category=self.income_cat,
            description="Salário dezembro", amount=Decimal("3000"), type="income", date=date(2026, 12, 5))
        Transaction.objects.create(user=self.user, wallet=self.wallet, category=self.expense_cat,
            description="Mercado", amount=Decimal("100"), type="expense", date=date(2026, 11, 5))
        url = reverse("transactions:transaction_list")

        self.assertContains(self.client.get(url, {"q": "salário"}), "Salário dezembro")
        self.assertNotContains(self.client.get(url, {"q": "salário"}), "Mercado")
        self.assertNotContains(self.client.get(url, {"type": "income"}), "Mercado")
        self.assertNotContains(self.client.get(url, {"date_from": "2026-12-01"}), "Mercado")

    def test_list_shows_only_own(self):
        Transaction.objects.create(user=self.user, wallet=self.wallet, category=self.expense_cat,
            description="Segredo", amount=Decimal("1"), type="expense")
        self.client.force_login(self.other)
        self.assertNotContains(self.client.get(reverse("transactions:transaction_list")), "Segredo")

class TransactionQueryCountTests(TestCase):
    def test_list_query_count_does_not_grow_with_rows(self):
        user = User.objects.create_user("q@test.com", "senha-forte-123", first_name="Q")
        wallet = Wallet.objects.create(user=user, name="N", type="cash")
        cat = Category.objects.get(user=user, name="Alimentação")
        self.client.force_login(user)

        def make(n):
            for _ in range(n):
                Transaction.objects.create(user=user, wallet=wallet, category=cat,
                    description="x", amount=Decimal("1"), type="expense")

        make(2)
        with CaptureQueriesContext(connection) as few:
            self.client.get(reverse("transactions:transaction_list"))
        make(10)
        with CaptureQueriesContext(connection) as many:
            self.client.get(reverse("transactions:transaction_list"))

        self.assertEqual(len(few), len(many))