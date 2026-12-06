from .models import Category

DEFAULT_CATEGORIES = {
    Category.Type.EXPENSE: [
        "Alimentação",
        "Transporte",
        "Moradia",
        "Saúde",
        "Educação",
        "Lazer",
        "Compras",
        "Contas",
    ],
    Category.Type.INCOME: [
        "Salário",
        "Freelance",
        "Investimentos",
        "Vendas",
        "Outros recebimentos",
    ],
}


def create_default_categories(user):
    """Cria as categorias padrão do usuário. Pode ser chamada várias vezes
    sem duplicar (ignora as que já existem). Retorna quantas foram criadas."""
    created_count = 0
    for category_type, names in DEFAULT_CATEGORIES.items():
        for name in names:
            exists = Category.objects.filter(
                user=user, type=category_type, name__iexact=name
            ).exists()
            if not exists:
                Category.objects.create(user=user, type=category_type, name=name)
                created_count += 1
    return created_count