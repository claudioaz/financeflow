from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from apps.categories.models import Category
from apps.transactions.models import Transaction
from apps.wallets.models import Wallet
from django.db import connection
from django.test.utils import CaptureQueriesContext


User = get_user_model()


class WalletBalanceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.wallet = Wallet.objects.create(
            user=self.user, name="Nubank", type="checking", initial_balance=Decimal("1000.00")
        )
        self.income_cat = Category.objects.get(user=self.user, name="Salário")
        self.expense_cat = Category.objects.get(user=self.user, name="Alimentação")

    def _tx(self, amount, category, tx_type):
        return Transaction.objects.create(
            user=self.user, wallet=self.wallet, category=category,
            description="x", amount=Decimal(amount), type=tx_type,
        )

    def test_balance_without_transactions_is_initial(self):
        self.assertEqual(self.wallet.current_balance, Decimal("1000.00"))

    def test_balance_formula(self):
        self._tx("3000.00", self.income_cat, "income")
        self._tx("250.75", self.expense_cat, "expense")
        self.assertEqual(self.wallet.current_balance, Decimal("3749.25"))

    def test_edit_and_delete_update_balance(self):
        tx = self._tx("250.75", self.expense_cat, "expense")
        tx.amount = Decimal("100.00")
        tx.save()
        self.assertEqual(self.wallet.current_balance, Decimal("900.00"))
        tx.delete()
        self.assertEqual(self.wallet.current_balance, Decimal("1000.00"))

    def test_negative_initial_balance_allowed(self):
        w = Wallet.objects.create(user=self.user, name="Cartão", type="other", initial_balance=Decimal("-300"))
        self.assertEqual(w.current_balance, Decimal("-300"))

    def test_wallet_with_transactions_cannot_be_deleted(self):
        self._tx("10.00", self.expense_cat, "expense")
        with self.assertRaises(ProtectedError):
            self.wallet.delete()

    def test_category_with_transactions_cannot_be_deleted(self):
        self._tx("10.00", self.expense_cat, "expense")
        with self.assertRaises(ProtectedError):
            self.expense_cat.delete()

    def test_wallet_name_unique_per_user_case_insensitive(self):
        from django.db import IntegrityError, transaction
        with self.assertRaises(IntegrityError), transaction.atomic():
            Wallet.objects.create(user=self.user, name="NUBANK", type="cash")


class WalletIsolationTests(TestCase):
    def setUp(self):
        self.a = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.b = User.objects.create_user("b@test.com", "senha-forte-123", first_name="B")
        self.wallet = Wallet.objects.create(user=self.a, name="Minha", type="cash")

    def test_other_user_gets_404(self):
        self.client.force_login(self.b)
        for name in ("wallet_update", "wallet_delete"):
            response = self.client.get(reverse(f"wallets:{name}", args=[self.wallet.pk]))
            self.assertEqual(response.status_code, 404)

    def test_list_shows_only_own_wallets(self):
        self.client.force_login(self.b)
        response = self.client.get(reverse("wallets:wallet_list"))
        self.assertNotContains(response, "Minha")

    def test_login_required(self):
        response = self.client.get(reverse("wallets:wallet_list"))
        self.assertEqual(response.status_code, 302)
        self.assertIn("/contas/entrar/", response["Location"])

class WalletQueryCountTests(TestCase):
    def test_wallet_list_query_count_does_not_grow_with_wallets(self):
        user = User.objects.create_user("q@test.com", "senha-forte-123", first_name="Q")
        cat = Category.objects.get(user=user, name="Alimentação")
        self.client.force_login(user)

        def make(n):
            for i in range(n):
                w = Wallet.objects.create(user=user, name=f"W{n}-{i}", type="cash")
                Transaction.objects.create(user=user, wallet=w, category=cat,
                    description="x", amount=Decimal("1"), type="expense")

        make(2)
        with CaptureQueriesContext(connection) as few:
            self.client.get(reverse("wallets:wallet_list"))
        make(8)
        with CaptureQueriesContext(connection) as many:
            self.client.get(reverse("wallets:wallet_list"))

        self.assertEqual(len(few), len(many))