import random
from datetime import timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.categories.models import Category
from apps.goals.models import Contribution, Goal
from apps.transactions.models import Transaction
from apps.wallets.models import Wallet

DEMO_EMAIL = "demo@financeflow.local"

EXPENSES = [
    ("Alimentação", "Supermercado", 180, 420),
    ("Alimentação", "Restaurante", 40, 120),
    ("Transporte", "Combustível", 150, 300),
    ("Transporte", "Aplicativo de transporte", 15, 60),
    ("Moradia", "Aluguel", 1400, 1400),
    ("Contas", "Energia elétrica", 110, 220),
    ("Contas", "Internet", 99, 99),
    ("Saúde", "Farmácia", 30, 150),
    ("Lazer", "Cinema", 40, 90),
    ("Compras", "Roupas", 80, 350),
    ("Educação", "Curso online", 49, 199),
]


class Command(BaseCommand):
    help = "Cria um usuário de demonstração com dados fictícios (6 meses)."

    def add_arguments(self, parser):
        parser.add_argument("--password", required=True, help="Senha do usuário de demonstração.")

    def handle(self, *args, **options):
        User = get_user_model()
        if User.objects.filter(email=DEMO_EMAIL).exists():
            raise CommandError(
                f"O usuário {DEMO_EMAIL} já existe. Exclua-o no admin para recriar os dados."
            )

        random.seed(42)  # dados reproduzíveis
        today = timezone.localdate()
        user = User.objects.create_user(DEMO_EMAIL, options["password"], first_name="Demo")

        nubank = Wallet.objects.create(user=user, name="Nubank", type="checking", initial_balance=Decimal("2500"))
        cash = Wallet.objects.create(user=user, name="Dinheiro", type="cash", initial_balance=Decimal("300"))
        savings = Wallet.objects.create(user=user, name="Poupança", type="savings", initial_balance=Decimal("8000"))

        def cat(name):
            return Category.objects.get(user=user, name=name)

        count = 0
        for months_ago in range(5, -1, -1):
            year, month = today.year, today.month - months_ago
            while month < 1:
                month += 12
                year -= 1
            base = today.replace(year=year, month=month, day=1)

            def day(n):
                limit = today if months_ago == 0 else base.replace(day=28)
                return min(base.replace(day=n), limit)

            Transaction.objects.create(user=user, wallet=nubank, category=cat("Salário"),
                description="Salário", amount=Decimal("6500"), type="income", date=day(5))
            if months_ago % 2 == 0:
                Transaction.objects.create(user=user, wallet=nubank, category=cat("Freelance"),
                    description="Projeto freelance", amount=Decimal(random.randint(800, 1800)),
                    type="income", date=day(18))
            Transaction.objects.create(user=user, wallet=savings, category=cat("Investimentos"),
                description="Rendimento", amount=Decimal(random.randint(60, 110)),
                type="income", date=day(10))
            count += 3

            for cat_name, desc, low, high in EXPENSES:
                Transaction.objects.create(
                    user=user,
                    wallet=random.choice([nubank, nubank, cash]),
                    category=cat(cat_name),
                    description=desc,
                    amount=Decimal(random.randint(low, high)),
                    type="expense",
                    date=day(random.randint(2, 27)),
                )
                count += 1

        goal = Goal.objects.create(
            user=user, name="Notebook novo", description="Para os estudos e projetos.",
            target_amount=Decimal("6000"), start_date=today - timedelta(days=120),
            deadline=today + timedelta(days=90),
        )
        for months_ago, value in ((4, 800), (3, 600), (2, 900), (1, 500)):
            Contribution.objects.create(goal=goal, amount=Decimal(value), date=today - timedelta(days=30 * months_ago))

        reserve = Goal.objects.create(
            user=user, name="Reserva de emergência", target_amount=Decimal("20000"),
            start_date=today - timedelta(days=200), deadline=today + timedelta(days=300),
        )
        Contribution.objects.create(goal=reserve, amount=Decimal("8000"), date=today - timedelta(days=150))

        self.stdout.write(self.style.SUCCESS(
            f"Usuário {DEMO_EMAIL} criado com {count} transações e 2 metas."
        ))