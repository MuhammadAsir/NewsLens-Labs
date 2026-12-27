from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.http import HttpResponse
from django.test import TestCase, override_settings
from django.urls import path

from newslens_site.urls import urlpatterns as site_urls

from .permissions import analyst_required, is_analyst

User = get_user_model()
PASSWORD = "pw-12345-xyz-Rahim"


@analyst_required
def analyst_page(request):
    return HttpResponse("analyst area")


# the real site urls plus one analyst-only page (no real analyst page exists yet)
urlpatterns = [path("analyst-only/", analyst_page)] + site_urls


def make_user(name, role="user", **extra):
    user = User.objects.create_user(name, password=PASSWORD, **extra)
    user.profile.role = role
    user.profile.save()
    return user


class IsAnalystTests(TestCase):
    def test_who_counts_as_analyst(self):
        self.assertFalse(is_analyst(AnonymousUser()))
        self.assertFalse(is_analyst(make_user("u")))
        self.assertTrue(is_analyst(make_user("a", role="analyst")))
        self.assertTrue(is_analyst(User.objects.create_superuser("boss", password=PASSWORD)))

    def test_user_without_profile_is_not_analyst(self):
        user = make_user("u")
        user.profile.delete()
        user = User.objects.get(pk=user.pk)
        self.assertFalse(is_analyst(user))


@override_settings(ROOT_URLCONF=__name__)
class AnalystRequiredTests(TestCase):
    def get(self):
        return self.client.get("/analyst-only/", secure=True)

    def test_guest_is_sent_to_login(self):
        response = self.get()
        self.assertRedirects(response, "/login/?next=/analyst-only/", fetch_redirect_response=False)

    def test_normal_user_gets_403(self):
        self.client.force_login(make_user("u"))
        self.assertEqual(self.get().status_code, 403)

    def test_analyst_gets_in(self):
        self.client.force_login(make_user("a", role="analyst"))
        response = self.get()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "analyst area")

    def test_superuser_gets_in(self):
        self.client.force_login(User.objects.create_superuser("boss", password=PASSWORD))
        self.assertEqual(self.get().status_code, 200)
