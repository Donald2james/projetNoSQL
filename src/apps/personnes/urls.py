"""Routes de l'application personnes."""
from django.urls import path
from apps.personnes import views

urlpatterns = [
    path("", views.personnes_list_create, name="personnes-list-create"),
    path("relations/", views.creer_relation, name="personnes-relations"),
    path("<str:personne_id>/", views.personne_detail_update, name="personne-detail-update"),
]
