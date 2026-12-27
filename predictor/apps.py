import os

from django.apps import AppConfig


class PredictorConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "predictor"

    def ready(self):
        # Off by default so the site (and /healthz) starts fast. WARM_MODEL=1 loads the LSTM at startup.
        if os.environ.get("WARM_MODEL") == "1":
            from . import services

            services.classify("আজ ঢাকায় ক্রিকেট ম্যাচে বাংলাদেশ দল জয়ী হয়েছে", model="lstm")
