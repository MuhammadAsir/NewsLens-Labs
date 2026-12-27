from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings

from .models import Prediction
from .tests import make_prediction, make_version

# The admin pages use {% static %}; in tests collectstatic has not run, so use the plain storage.
PLAIN_STATIC = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}


@override_settings(STORAGES=PLAIN_STATIC)
class AdminTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser("boss", password="pw-12345-xyz")
        self.client.force_login(self.admin_user)
        self.version = make_version()

    def test_admin_pages_open(self):
        make_prediction(self.admin_user, self.version)
        for name in ("modelversion", "prediction", "batchjob", "batchresult"):
            response = self.client.get(f"/admin/predictor/{name}/", secure=True)
            self.assertEqual(response.status_code, 200, name)

    def test_prediction_admin_shows_only_first_80_characters(self):
        make_prediction(self.admin_user, self.version, text="ক" * 80 + "SECRET-TAIL")
        prediction = Prediction.objects.get()
        page = self.client.get(f"/admin/predictor/prediction/{prediction.pk}/change/", secure=True)
        self.assertContains(page, "ক" * 80)
        self.assertNotContains(page, "SECRET-TAIL")

    def test_model_version_cannot_be_added_or_deleted_in_admin(self):
        self.assertEqual(self.client.get("/admin/predictor/modelversion/add/", secure=True).status_code, 403)
        delete = self.client.get(f"/admin/predictor/modelversion/{self.version.pk}/delete/", secure=True)
        self.assertEqual(delete.status_code, 403)

    def test_model_version_change_form_is_read_only(self):
        page = self.client.get(f"/admin/predictor/modelversion/{self.version.pk}/change/", secure=True)
        self.assertNotContains(page, 'name="test_accuracy"')

    def test_non_staff_user_cannot_open_admin(self):
        self.client.logout()
        user = get_user_model().objects.create_user("rahim", password="pw-12345-xyz")
        self.client.force_login(user)
        response = self.client.get("/admin/predictor/prediction/", secure=True)
        self.assertEqual(response.status_code, 302)  # sent to the admin login page
