from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from apps.categories.services import create_default_categories


class Command(BaseCommand):
    help = "Cria as categorias padrão para todos os usuários existentes."

    def handle(self, *args, **options):
        User = get_user_model()
        for user in User.objects.all():
            created = create_default_categories(user)
            self.stdout.write(f"{user.email}: {created} categoria(s) criada(s)")