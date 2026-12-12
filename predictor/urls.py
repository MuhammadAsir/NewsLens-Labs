from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("predict/<int:pk>/", views.prediction_detail, name="prediction_detail"),
    path("predict/history/", views.history, name="history"),
]
