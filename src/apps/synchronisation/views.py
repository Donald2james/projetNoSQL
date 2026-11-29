"""Vues REST pour le suivi et la reprise de la synchronisation Outbox (MongoDB -> Neo4j)."""
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from services.mongodb import get_db
from services.outbox import traiter_evenement


@require_http_methods(["GET"])
def sync_status(request):
    """GET /api/synchronisation/status/ : retourne le nombre d'événements par statut."""
    db = get_db()
    return JsonResponse({
        "en_attente": db.evenements.count_documents({"statut": "en_attente"}),
        "traite": db.evenements.count_documents({"statut": "traite"}),
        "erreur": db.evenements.count_documents({"statut": "erreur"}),
    })


@csrf_exempt
@require_http_methods(["POST"])
def sync_run(request):
    """POST /api/synchronisation/run/ : traite les événements en attente ou en erreur."""
    db = get_db()
    events = list(
        db.evenements.find({"statut": {"$in": ["en_attente", "erreur"]}}).sort("date_creation", 1).limit(500)
    )
    traites = 0
    erreurs = 0
    for evt in events:
        if traiter_evenement(evt):
            traites += 1
        else:
            erreurs += 1

    return JsonResponse({"total_lus": len(events), "traites": traites, "erreurs": erreurs})
