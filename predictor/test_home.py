"""Step 10: what the Home page HTML contains. JS behaviour is checked by scripts/ui_check.mjs (Playwright)."""
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from newslens_site.testing import PLAIN_STATIC

from .constants import CATEGORIES
from .templatetags.newspaper import model_max_len

User = get_user_model()


@override_settings(STORAGES=PLAIN_STATIC)
class HomePageTests(TestCase):
    def get(self):
        return self.client.get("/", secure=True)

    def test_guest_gets_200_and_the_form(self):
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-article-form')
        self.assertContains(response, 'name="text"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_textarea_has_bangla_placeholder_and_a_hidden_label(self):
        response = self.get()
        self.assertContains(response, 'placeholder="এখানে একটি পুরো বাংলা সংবাদ paste করুন…"')
        self.assertContains(response, 'lang="bn"')
        self.assertContains(response, '<label for="id_text" class="sr-only">Article</label>', html=True)

    def test_round_button_has_an_accessible_name(self):
        self.assertContains(self.get(), 'aria-label="Classify"')

    def test_numbers_come_from_the_files_not_the_template(self):
        response = self.get()
        self.assertEqual(model_max_len(), 300)  # model_config.json today
        self.assertContains(response, f"reads up to {model_max_len()} Bangla words and picks one of {len(CATEGORIES)} news sections")
        self.assertContains(response, f"the model reads the first {model_max_len()} words")

    def test_guest_note_and_batch_link_go_through_login(self):
        response = self.get()
        self.assertContains(response, "Pressing Enter asks you to log in, and your text is kept.")
        self.assertContains(response, 'href="/login/?next=/predict/batch/"')

    def test_logged_in_note_and_batch_link(self):
        self.client.force_login(User.objects.create_user("rina", password="pw-12345-xyz-Rina"))
        response = self.get()
        self.assertContains(response, "Predictions you make are saved to your History.")
        self.assertContains(response, 'href="/predict/batch/"')
        self.assertNotContains(response, "Pressing Enter asks you to log in")

    def test_error_keeps_the_text_and_is_linked_to_the_box(self):
        response = self.client.post("/", {"text": "hello world"}, secure=True)
        html = response.content.decode()
        self.assertIn("hello world</textarea>", html)
        self.assertIn('aria-invalid="true"', html)
        self.assertIn('aria-describedby="id_text_error"', html)
        self.assertIn('id="id_text_error"', html)

    def test_home_js_is_loaded_only_on_home(self):
        self.assertContains(self.get(), "js/home.js")
        self.assertNotContains(self.client.get("/login/", secure=True), "js/home.js")
