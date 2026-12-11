from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import RequestFactory, TestCase

from .context_processors import roles
from django.test import override_settings
from newslens_site.testing import PLAIN_STATIC

User = get_user_model()
PASSWORD = "pw-12345-xyz-Rahim"


@override_settings(STORAGES=PLAIN_STATIC)
class RolesContextProcessorTests(TestCase):
    def is_analyst_for(self, user):
        request = RequestFactory().get("/")
        request.user = user
        return roles(request)["is_analyst"]

    def test_values_for_each_kind_of_user(self):
        normal = User.objects.create_user("u", password=PASSWORD)
        analyst = User.objects.create_user("a", password=PASSWORD)
        analyst.profile.role = "analyst"
        analyst.profile.save()
        boss = User.objects.create_superuser("boss", password=PASSWORD)

        self.assertFalse(self.is_analyst_for(AnonymousUser()))
        self.assertFalse(self.is_analyst_for(normal))
        self.assertTrue(self.is_analyst_for(analyst))
        self.assertTrue(self.is_analyst_for(boss))

    def test_is_in_every_template_context(self):
        response = self.client.get("/login/", secure=True)
        self.assertIn("is_analyst", response.context)
        self.assertFalse(response.context["is_analyst"])
