from django.urls import path

from . import views

urlpatterns = [
    path("predict/<int:pk>/", views.prediction_detail, name="prediction_detail"),
]
