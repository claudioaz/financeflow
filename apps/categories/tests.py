from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.categories.models import Category
from apps.categories.services import create_default_categories

User = get_user_model()


class CategoryTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user("a@test.com", "senha-forte-123", first_name="A")
        self.other = User.objects.create_user("b@test.com", "senha-forte-123", first_name="B")

    def test_new_user_gets_13_default_categories(self):
        self.assertEqual(Category.objects.filter(user=self.user).count(), 13)
        self.assertEqual(Category.objects.filter(user=self.user, type="expense").count(), 8)

    def test_seed_is_idempotent(self):
        self.assertEqual(create_default_categories(self.user), 0)
        self.assertEqual(Category.objects.filter(user=self.user).count(), 13)

    def test_duplicate_name_same_type_rejected(self):
        self.client.force_login(self.user)
        self.client.post(reverse("categories:category_create"), {"name": "alimentação", "type": "expense", "is_active": "on"})
        self.assertEqual(Category.objects.filter(user=self.user, name__iexact="alimentação").count(), 1)

    def test_same_name_other_type_allowed(self):
        self.client.force_login(self.user)
        self.client.post(reverse("categories:category_create"), {"name": "Pets", "type": "expense", "is_active": "on"})
        self.client.post(reverse("categories:category_create"), {"name": "Pets", "type": "income", "is_active": "on"})
        self.assertEqual(Category.objects.filter(user=self.user, name="Pets").count(), 2)

    def test_type_cannot_be_changed_on_edit(self):
        self.client.force_login(self.user)
        cat = Category.objects.get(user=self.user, name="Salário")
        self.client.post(reverse("categories:category_update", args=[cat.pk]),
                         {"name": "Salário", "type": "expense", "is_active": "on"})
        cat.refresh_from_db()
        self.assertEqual(cat.type, "income")

    def test_other_user_gets_404(self):
        cat = Category.objects.filter(user=self.user).first()
        self.client.force_login(self.other)
        self.assertEqual(self.client.get(reverse("categories:category_update", args=[cat.pk])).status_code, 404)