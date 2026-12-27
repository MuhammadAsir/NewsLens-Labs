"""Shared test helpers."""

# Pages use {% static %}. In tests collectstatic has not run, so the production manifest storage
# cannot find the files; tests that render pages use Django's plain storage instead.
PLAIN_STATIC = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
}
