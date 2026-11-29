"""Routes de l'application familles."""
from django.urls import path
from apps.familles import views

urlpatterns = [
    path("", views.familles_list_create, name="familles-list-create"),
    path("<str:famille_id>/", views.famille_detail, name="famille-detail"),
]
