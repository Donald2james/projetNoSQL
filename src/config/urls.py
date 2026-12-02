"""Routage principal des URLs de l'application Django."""
from django.http import JsonResponse
from django.urls import include, path

from services.mongodb import ping_mongodb
from services.neo4j import ping_neo4j


def api_index(request):
    """Page d'accueil : liste toutes les routes disponibles."""
    return JsonResponse({
        "projet": "P19 – Généalogie : familles et patrimoine oral",
        "version": "1.0.0",
        "description": "API REST – IFT533 NoSQL 2026-2027",
        "routes": {
            "GET /api/health/": "Santé de l'application (Django + MongoDB + Neo4j)",
            "GET|POST /api/familles/": "Liste et création de familles",
            "GET /api/familles/<id>/": "Détail d'une famille (membres, récits)",
            "GET|POST /api/personnes/": "Recherche multicritère (Q6) et création",
            "GET|PATCH /api/personnes/<id>/": "Fiche détaillée + verrouillage optimiste (E5)",
            "POST /api/personnes/relations/": "Création de relations PARENT_DE ou MARIE_A",
            "GET /api/genealogie/<id>/ascendants/": "Q1 – Ascendants (N générations)",
            "GET /api/genealogie/<id>/descendants/": "Q2 – Descendants (N générations)",
            "GET /api/genealogie/<id>/cousins/": "Q3 – Cousins au degré N",
            "GET /api/genealogie/ancetre-commun/": "Q4 – Ancêtre commun le plus proche",
            "GET /api/genealogie/lien/": "Q8 – Chemin de parenté le plus court",
            "GET|POST /api/patrimoine/recits/": "Q5 – Récits et patrimoine oral",
            "GET /api/patrimoine/recits/<id>/": "Détail d'un récit avec personnes associées",
            "GET|POST /api/patrimoine/documents/": "Documents liés aux personnes/familles",
            "POST /api/doublons/detecter/": "Q7 – Détection des doublons",
            "GET /api/doublons/": "Liste des doublons détectés",
            "POST /api/doublons/fusionner/": "Fusion avec verrouillage optimiste (E5)",
            "GET /api/synchronisation/status/": "Statut de la file Outbox",
            "POST /api/synchronisation/run/": "Reprise des événements en attente",
            "GET /api/analytique/": "E6 – 4 traitements analytiques",
        },
    })


def health_check(request):
    """Endpoint de vérification de santé : teste Django, MongoDB et Neo4j."""
    status_code = 200
    result = {"django": {"ok": True}}

    try:
        result["mongodb"] = ping_mongodb()
    except Exception as exc:
        result["mongodb"] = {"ok": False, "error": str(exc)}
        status_code = 503

    try:
        result["neo4j"] = ping_neo4j()
    except Exception as exc:
        result["neo4j"] = {"ok": False, "error": str(exc)}
        status_code = 503

    return JsonResponse(result, status=status_code)


from django.views.generic import TemplateView

urlpatterns = [
    # Page d'accueil du front‑end React (build) – rend le index.html généré
    path("", TemplateView.as_view(template_name="index.html"), name="frontend-index"),
    path("api/", api_index, name="api-index"),
    path("api/health/", health_check, name="health-check"),
    path("api/familles/", include("apps.familles.urls")),
    path("api/personnes/", include("apps.personnes.urls")),
    path("api/genealogie/", include("apps.genealogie.urls")),
    path("api/patrimoine/", include("apps.patrimoine.urls")),
    path("api/doublons/", include("apps.doublons.urls")),
    path("api/synchronisation/", include("apps.synchronisation.urls")),
    path("api/analytique/", include("apps.analytique.urls")),
]
