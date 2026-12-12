from django.contrib.auth import get_user_model
from django.test import Client, TestCase

from .models import UserProfile
from django.test import override_settings
from newslens_site.testing import PLAIN_STATIC

User = get_user_model()
PASSWORD = "pw-12345-xyz-Rahim"


class SignalTests(TestCase):
    def test_new_user_gets_a_profile_with_role_user(self):
        user = User.objects.create_user("rahim", password=PASSWORD)
        self.assertEqual(user.profile.role, "user")

    def test_superuser_gets_a_profile_too(self):
        user = User.objects.create_superuser("boss", password=PASSWORD)
        self.assertEqual(UserProfile.objects.filter(user=user).count(), 1)

    def test_saving_an_existing_user_does_not_add_a_second_profile(self):
        user = User.objects.create_user("rahim", password=PASSWORD)
        user.email = "a@example.com"
        user.save()
        self.assertEqual(UserProfile.objects.filter(user=user).count(), 1)


@override_settings(STORAGES=PLAIN_STATIC)
class RegisterTests(TestCase):
    def post(self, **extra):
        data = {"username": "rahim", "password1": PASSWORD, "password2": PASSWORD}
        data.update(extra)
        return self.client.post("/register/", data, secure=True)

    def test_register_creates_user_with_role_user_and_logs_in(self):
        response = self.post()
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        user = User.objects.get(username="rahim")
        self.assertEqual(user.profile.role, "user")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_email_is_optional(self):
        self.post()
        self.assertEqual(User.objects.get().email, "")
        self.client.logout()
        self.post(username="karim", email="k@example.com")
        self.assertEqual(User.objects.get(username="karim").email, "k@example.com")

    def test_password_is_stored_hashed(self):
        self.post()
        stored = User.objects.get().password
        self.assertNotEqual(stored, PASSWORD)
        self.assertNotIn(PASSWORD, stored)
        self.assertTrue(stored.startswith("pbkdf2_sha256$"))

    def test_mismatched_passwords_create_no_user(self):
        response = self.post(password2="something-else-123")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(User.objects.count(), 0)

    def test_safe_next_is_followed(self):
        response = self.post(next="/healthz")
        self.assertRedirects(response, "/healthz", fetch_redirect_response=False)

    def test_external_next_is_rejected(self):
        for bad in ("https://evil.example", "//evil.example", "http://testserver/x"):
            User.objects.all().delete()
            self.client.logout()
            response = self.post(next=bad)
            self.assertRedirects(response, "/", fetch_redirect_response=False, msg_prefix=bad)


@override_settings(STORAGES=PLAIN_STATIC)
class LoginLogoutTests(TestCase):
    def setUp(self):
        User.objects.create_user("rahim", password=PASSWORD)

    def login(self, **extra):
        return self.client.post("/login/", {"username": "rahim", "password": PASSWORD, **extra}, secure=True)

    def test_login_goes_home_by_default(self):
        self.assertRedirects(self.login(), "/", fetch_redirect_response=False)

    def test_login_follows_safe_next(self):
        self.assertRedirects(self.login(next="/healthz"), "/healthz", fetch_redirect_response=False)

    def test_login_rejects_external_next(self):
        for bad in ("https://evil.example", "//evil.example"):
            self.client.logout()
            self.assertRedirects(self.login(next=bad), "/", fetch_redirect_response=False, msg_prefix=bad)

    def test_wrong_password_stays_on_login_page(self):
        response = self.client.post("/login/", {"username": "rahim", "password": "wrong"}, secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_get_logout_is_not_allowed(self):
        self.login()
        self.assertEqual(self.client.get("/logout/", secure=True).status_code, 405)
        self.assertIn("_auth_user_id", self.client.session)  # still logged in

    def test_post_logout_logs_out(self):
        self.login()
        response = self.client.post("/logout/", secure=True)
        self.assertRedirects(response, "/", fetch_redirect_response=False)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_csrf_is_enforced_on_login(self):
        strict = Client(enforce_csrf_checks=True)
        response = strict.post("/login/", {"username": "rahim", "password": PASSWORD}, secure=True)
        self.assertEqual(response.status_code, 403)


@override_settings(STORAGES=PLAIN_STATIC)
class FormFieldsLayoutTests(TestCase):
    """partials/form_fields.html: label without colon, error under the input, aria links (DESIGN.md §6)."""

    def test_label_has_no_colon(self):
        response = self.client.get("/login/", secure=True)
        self.assertContains(response, '<label for="id_username">Username</label>', html=True)
        self.assertNotContains(response, "Username:")

    def test_error_comes_after_its_input_and_is_linked(self):
        response = self.client.post(
            "/register/", {"username": "rahim", "password1": PASSWORD, "password2": "other"}, secure=True
        )
        html = response.content.decode()
        input_at = html.index('id="id_password2"')
        error_at = html.index('id="id_password2_error"')
        self.assertLess(input_at, error_at)
        tag = html[html.rindex("<input", 0, input_at):html.index(">", input_at)]
        self.assertIn('aria-invalid="true"', tag)
        self.assertIn('aria-describedby="id_password2_helptext id_password2_error"', tag)
