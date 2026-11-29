"""Routes de l'application analytique."""
from django.urls import path
from apps.analytique import views

urlpatterns = [
    path("", views.analytique_global, name="analytique-global"),
]
