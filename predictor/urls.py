from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("predict/<int:pk>/", views.prediction_detail, name="prediction_detail"),
    path("predict/history/", views.history, name="history"),
    path("predict/<int:pk>/delete/", views.prediction_delete, name="prediction_delete"),
    path("predict/batch/", views.batch, name="batch"),
    path("predict/batch/<int:pk>/", views.batch_detail, name="batch_detail"),
    path("predict/batch/<int:pk>/download/", views.batch_download, name="batch_download"),
]
