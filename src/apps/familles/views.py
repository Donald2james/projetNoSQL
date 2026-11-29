"""Vues REST pour la gestion des familles (MongoDB + Neo4j)."""
import json
import uuid
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from services.mongodb import get_db
from services.outbox import enregistrer_evenement, traiter_evenement


@csrf_exempt
@require_http_methods(["GET", "POST"])
def familles_list_create(request):
    """
    GET /api/familles/?region=...&limit=20&skip=0 : liste les familles.
    POST /api/familles/ : crée une nouvelle famille dans MongoDB et Neo4j.
    """
    db = get_db()

    if request.method == "GET":
        filtre = {}
        region = request.GET.get("region")
        if region:
            filtre["region"] = region
        nom = request.GET.get("nom")
        if nom:
            filtre["nom"] = {"$regex": nom, "$options": "i"}

        limit = min(int(request.GET.get("limit", 20)), 100)
        skip = max(int(request.GET.get("skip", 0)), 0)

        total = db.familles.count_documents(filtre)
        docs = list(db.familles.find(filtre).skip(skip).limit(limit))
        return JsonResponse({"total": total, "limit": limit, "skip": skip, "items": docs})

    # POST : création d'une famille
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    nom = (payload.get("nom") or "").strip()
    if not nom:
        return JsonResponse({"error": "Le champ 'nom' est obligatoire"}, status=400)

    famille = {
        "_id": payload.get("_id") or f"F-{uuid.uuid4().hex[:8]}",
        "nom": nom,
        "origine": payload.get("origine", ""),
        "region": payload.get("region", ""),
        "description": payload.get("description", ""),
    }
    db.familles.insert_one(famille)

    evt = enregistrer_evenement("FAMILLE_CREEE", famille)
    traiter_evenement(evt)
    return JsonResponse(famille, status=201)


@require_http_methods(["GET"])
def famille_detail(request, famille_id: str):
    """GET /api/familles/<famille_id>/ : retourne les détails d'une famille et ses statistiques."""
    db = get_db()
    famille = db.familles.find_one({"_id": famille_id})
    if not famille:
        return JsonResponse({"error": "Famille introuvable"}, status=404)

    famille["nb_membres"] = db.personnes.count_documents({"famille_id": famille_id, "statut": "actif"})
    famille["nb_recits"] = db.recits.count_documents({"famille_id": famille_id})
    return JsonResponse(famille)
