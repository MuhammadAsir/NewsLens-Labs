from django.conf import settings
from django.contrib import admin
from django.urls import include, path
from django.views.generic import TemplateView

from . import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("healthz", views.healthz, name="healthz"),
    path("", include("accounts.urls")),
    path("", include("predictor.urls")),
    path("", include("analysis.urls")),
]

if settings.DEBUG:  # development-only page that shows the Tailwind/daisyUI build works
    urlpatterns += [path("_dev/toolchain/", TemplateView.as_view(template_name="_toolchain_test.html"))]
