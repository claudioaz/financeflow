from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class AccountTests(TestCase):
    def test_signup_creates_user_and_logs_in(self):
        response = self.client.post(reverse("accounts:signup"), {
            "first_name": "Ana", "last_name": "Silva", "email": "Ana@Test.com",
            "password1": "senha-forte-9876", "password2": "senha-forte-9876",
        })
        self.assertRedirects(response, reverse("dashboard:home"))
        user = User.objects.get()
        self.assertEqual(user.email, "ana@test.com")  # normalizado para minúsculas

    def test_duplicate_email_rejected_case_insensitive(self):
        User.objects.create_user("ana@test.com", "senha-forte-123", first_name="Ana")
        self.client.post(reverse("accounts:signup"), {
            "first_name": "Outra", "email": "ANA@test.com",
            "password1": "senha-forte-9876", "password2": "senha-forte-9876",
        })
        self.assertEqual(User.objects.count(), 1)

    def test_login_with_email(self):
        User.objects.create_user("ana@test.com", "senha-forte-123", first_name="Ana")
        response = self.client.post(reverse("accounts:login"), {"username": "ana@test.com", "password": "senha-forte-123"})
        self.assertEqual(response.status_code, 302)

    def test_wrong_password_does_not_login(self):
        User.objects.create_user("ana@test.com", "senha-forte-123", first_name="Ana")
        self.client.post(reverse("accounts:login"), {"username": "ana@test.com", "password": "errada"})
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_requires_post(self):
        user = User.objects.create_user("ana@test.com", "senha-forte-123", first_name="Ana")
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)
        self.client.post(reverse("accounts:logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_protected_pages_redirect_to_login(self):
        for name in ("dashboard:home", "categories:category_list", "wallets:wallet_list",
                     "transactions:transaction_list", "goals:goal_list", "reports:overview"):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 302, name)
            self.assertIn("/contas/entrar/", response["Location"], name)


class SecuritySettingsTests(TestCase):
    def test_custom_404_page(self):
        response = self.client.get("/pagina-que-nao-existe/")
        self.assertEqual(response.status_code, 404)
        self.assertContains(response, "Página não encontrada", status_code=404)

    def test_clickjacking_header(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response["X-Frame-Options"], "DENY")

    def test_nosniff_header(self):
        response = self.client.get(reverse("accounts:login"))
        self.assertEqual(response["X-Content-Type-Options"], "nosniff")

    def test_forms_require_csrf(self):
        from django.test import Client
        strict = Client(enforce_csrf_checks=True)
        response = strict.post(reverse("accounts:login"), {"username": "a@a.com", "password": "x"})
        self.assertEqual(response.status_code, 403)

    def test_password_is_hashed(self):
        user = User.objects.create_user("h@test.com", "senha-forte-123", first_name="H")
        self.assertNotEqual(user.password, "senha-forte-123")
        self.assertNotIn("senha-forte-123", user.password)
        self.assertIn("$", user.password)  # formato algoritmo$salt$hash

    def test_login_next_open_redirect_blocked(self):
        User.objects.create_user("n@test.com", "senha-forte-123", first_name="N")
        response = self.client.post(
            reverse("accounts:login") + "?next=https://evil.example.com/",
            {"username": "n@test.com", "password": "senha-forte-123"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertNotIn("evil.example.com", response["Location"])