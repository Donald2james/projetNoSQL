"""Routes de l'application synchronisation."""
from django.urls import path
from apps.synchronisation import views

urlpatterns = [
    path("status/", views.sync_status, name="sync-status"),
    path("run/", views.sync_run, name="sync-run"),
]
