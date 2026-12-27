import importlib

from django.test import TestCase, override_settings
from django.urls import clear_url_caches

import newslens_site.urls
from newslens_site.testing import PLAIN_STATIC


@override_settings(STORAGES=PLAIN_STATIC)
class ToolchainPageTests(TestCase):
    def tearDown(self):
        importlib.reload(newslens_site.urls)  # back to the normal (DEBUG=False) url list
        clear_url_caches()

    def reload_urls(self):
        importlib.reload(newslens_site.urls)
        clear_url_caches()

    def test_not_available_when_debug_is_false(self):
        with override_settings(DEBUG=False):
            self.reload_urls()
            self.assertEqual(self.client.get("/_dev/toolchain/", secure=True).status_code, 404)

    def test_available_when_debug_is_true(self):
        with override_settings(DEBUG=True):
            self.reload_urls()
            response = self.client.get("/_dev/toolchain/", secure=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'data-theme="newslens"')
