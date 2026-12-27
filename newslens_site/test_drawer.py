import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from newslens_site.testing import PLAIN_STATIC

User = get_user_model()
PASSWORD = "pw-12345-xyz-Rahim"

EXPLORE = ['href="/"', 'href="/story/"', 'href="/model-card/"']
PREDICT = ['href="/predict/batch/"', 'href="/predict/history/"']
ANALYST = ['href="/predict/fresh/"']
ADMIN = ['href="/admin/"']


@override_settings(STORAGES=PLAIN_STATIC)
class DrawerTests(TestCase):
    def drawer(self, user=None, path="/"):
        if user:
            self.client.force_login(user)
        html = self.client.get(path, secure=True).content.decode()
        start = html.index('<nav aria-label="Main"')
        return html[start:html.index("</nav>", start)]

    def make(self, name, role="user", **extra):
        user = User.objects.create_user(name, password=PASSWORD, **extra)
        user.profile.role = role
        user.profile.save()
        return user

    def assert_items(self, nav, present, absent):
        for item in present:
            self.assertIn(item, nav)
        for item in absent:
            self.assertNotIn(item, nav)

    def test_guest_sees_explore_and_login_buttons_only(self):
        nav = self.drawer()
        self.assert_items(nav, EXPLORE + ['href="/login/"', 'href="/register/"'], PREDICT + ANALYST + ADMIN)
        self.assertNotIn("Predict", nav)
        self.assertNotIn("/logout/", nav)

    def test_normal_user_sees_predict_but_not_analyst_or_admin(self):
        nav = self.drawer(self.make("u"))
        self.assert_items(nav, EXPLORE + PREDICT, ANALYST + ADMIN + ['href="/login/"'])
        self.assertNotIn("Analyst", nav)
        self.assertIn("u", nav)
        self.assertIn("User", nav)  # role

    def test_analyst_sees_fresh_data(self):
        nav = self.drawer(self.make("a", role="analyst"))
        self.assert_items(nav, EXPLORE + PREDICT + ANALYST, ADMIN)
        # The Fresh-data link itself is in the nav (not just the word "Analyst", which is also the role line).
        self.assertRegex(nav, r'<a href="/predict/fresh/" class="nav-link[^"]*" data-tip="Fresh-data"')
        # A normal user does not get the link.
        self.client.logout()
        self.assertNotIn('href="/predict/fresh/"', self.drawer(self.make("u")))

    def test_staff_sees_admin_but_is_not_an_analyst(self):
        nav = self.drawer(self.make("s", is_staff=True))
        self.assert_items(nav, EXPLORE + PREDICT + ADMIN, ANALYST)

    def test_superuser_sees_everything(self):
        nav = self.drawer(User.objects.create_superuser("boss", password=PASSWORD))
        self.assert_items(nav, EXPLORE + PREDICT + ANALYST + ADMIN, [])
        self.assertIn("Superuser", nav)

    def test_home_is_marked_as_current_page(self):
        nav = self.drawer()
        self.assertEqual(nav.count('aria-current="page"'), 1)
        self.assertRegex(nav, r'<a href="/"[^>]*aria-current="page"')

    def test_model_card_is_marked_as_current_page(self):
        nav = self.drawer(path="/model-card/")
        self.assertEqual(nav.count('aria-current="page"'), 1)
        self.assertRegex(nav, r'<a href="/model-card/"[^>]*aria-current="page"')

    def test_fresh_data_is_marked_as_current_page_for_an_analyst(self):
        nav = self.drawer(self.make("a", role="analyst"), path="/predict/fresh/")
        self.assertEqual(nav.count('aria-current="page"'), 1)
        self.assertRegex(nav, r'<a href="/predict/fresh/"[^>]*aria-current="page"')

    def test_model_card_and_fresh_links_use_url_names(self):
        source = (settings.BASE_DIR / "templates" / "partials" / "drawer.html").read_text(encoding="utf-8")
        self.assertIn("{% url 'model_card' %}", source)
        self.assertIn("{% url 'fresh' %}", source)
        self.assertNotIn('href="/model-card/"', source)
        self.assertNotIn('href="/predict/fresh/"', source)

    def test_login_page_marks_the_login_button(self):
        nav = self.drawer(path="/login/")
        self.assertEqual(nav.count('aria-current="page"'), 1)
        self.assertRegex(nav, r'<a href="/login/"[^>]*aria-current="page"')

    def test_logout_is_a_post_form_with_csrf(self):
        nav = self.drawer(self.make("u"))
        form = re.search(r'<form method="post" action="/logout/">(.*?)</form>', nav, re.S)
        self.assertIsNotNone(form)
        self.assertIn('name="csrfmiddlewaretoken"', form.group(1))
        self.assertIn('type="submit"', form.group(1))
        self.assertNotIn('href="/logout/"', nav)

    def test_pages_use_the_layout(self):
        for path in ("/", "/login/", "/register/", "/nonexistent/"):
            html = self.client.get(path, secure=True).content.decode()
            self.assertIn('data-theme="newslens"', html, path)
            self.assertIn('id="app-drawer"', html, path)
            self.assertIn("/static/css/app.built.css", html, path)
