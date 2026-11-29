"""Routes de l'application genealogie (requêtes graphe Neo4j)."""
from django.urls import path
from apps.genealogie import views

urlpatterns = [
    path("ancetre-commun/", views.ancetre_commun, name="genealogie-ancetre-commun"),
    path("lien/", views.lien_parente, name="genealogie-lien"),
    path("<str:personne_id>/ascendants/", views.ascendants, name="genealogie-ascendants"),
    path("<str:personne_id>/descendants/", views.descendants, name="genealogie-descendants"),
    path("<str:personne_id>/cousins/", views.cousins, name="genealogie-cousins"),
]
