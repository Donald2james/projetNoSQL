"""Vues REST pour la gestion du patrimoine oral : récits (Q5) et documents dans MongoDB."""
import json
import uuid
from datetime import datetime, timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from services.mongodb import get_db


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@csrf_exempt
@require_http_methods(["GET", "POST"])
def recits_list_create(request):
    """
    GET /api/patrimoine/recits/?famille_id=...&personne_id=...&type=...&region=...&q=...
    (Requête Q5 : récits d'une famille + filtres et recherche plein texte).
    POST /api/patrimoine/recits/ : crée un récit rattaché à une famille et des personnes.
    """
    db = get_db()

    if request.method == "GET":
        filtre: dict = {}
        if famille_id := request.GET.get("famille_id"):
            filtre["famille_id"] = famille_id
        if personne_id := request.GET.get("personne_id"):
            filtre["$or"] = [{"auteur_id": personne_id}, {"personnes_associees": personne_id}]
        if type_r := request.GET.get("type"):
            filtre["type"] = type_r
        if region := request.GET.get("region"):
            filtre["region"] = region
        if q := request.GET.get("q"):
            filtre["$text"] = {"$search": q}

        limit = min(int(request.GET.get("limit", 20)), 100)
        skip = max(int(request.GET.get("skip", 0)), 0)

        total = db.recits.count_documents(filtre)
        items = list(db.recits.find(filtre).skip(skip).limit(limit))
        return JsonResponse({"total": total, "limit": limit, "skip": skip, "items": items})

    # POST : création d'un récit
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    titre = (payload.get("titre") or "").strip()
    contenu = (payload.get("contenu") or "").strip()
    type_r = payload.get("type", "recit")
    if not titre or not contenu:
        return JsonResponse({"error": "Les champs 'titre' et 'contenu' sont obligatoires"}, status=400)
    if type_r not in ("recit", "conte", "chant", "temoignage"):
        return JsonResponse({"error": "Type invalide (recit, conte, chant, temoignage)"}, status=400)

    recit = {
        "_id": payload.get("_id") or f"R-{uuid.uuid4().hex[:8]}",
        "titre": titre,
        "type": type_r,
        "contenu": contenu,
        "langue": payload.get("langue", "français"),
        "region": payload.get("region", ""),
        "auteur_id": payload.get("auteur_id"),
        "personnes_associees": payload.get("personnes_associees", []),
        "famille_id": payload.get("famille_id"),
        "date_creation": _now_iso(),
    }
    db.recits.insert_one(recit)
    return JsonResponse(recit, status=201)


@require_http_methods(["GET"])
def recit_detail(request, recit_id: str):
    """GET /api/patrimoine/recits/<recit_id>/ : détail d'un récit avec personnes associées."""
    db = get_db()
    recit = db.recits.find_one({"_id": recit_id})
    if not recit:
        return JsonResponse({"error": "Récit introuvable"}, status=404)

    ids_personnes = list(recit.get("personnes_associees") or [])
    if recit.get("auteur_id"):
        ids_personnes.append(recit["auteur_id"])

    personnes = list(
        db.personnes.find(
            {"_id": {"$in": ids_personnes}},
            {"_id": 1, "nom": 1, "prenom": 1},
        )
    )
    recit["personnes_details"] = personnes
    return JsonResponse(recit)


@csrf_exempt
@require_http_methods(["GET", "POST"])
def documents_list_create(request):
    """
    GET /api/patrimoine/documents/?personne_id=...&famille_id=...
    POST /api/patrimoine/documents/ : enregistre un document (audio, photo, acte, manuscrit).
    """
    db = get_db()

    if request.method == "GET":
        filtre: dict = {}
        if personne_id := request.GET.get("personne_id"):
            filtre["personne_id"] = personne_id
        if famille_id := request.GET.get("famille_id"):
            filtre["famille_id"] = famille_id

        limit = min(int(request.GET.get("limit", 20)), 100)
        skip = max(int(request.GET.get("skip", 0)), 0)
        total = db.documents.count_documents(filtre)
        items = list(db.documents.find(filtre).skip(skip).limit(limit))
        return JsonResponse({"total": total, "limit": limit, "skip": skip, "items": items})

    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    nom = (payload.get("nom") or "").strip()
    chemin = (payload.get("chemin_fichier") or "").strip()
    if not nom or not chemin:
        return JsonResponse({"error": "Les champs 'nom' et 'chemin_fichier' sont obligatoires"}, status=400)

    doc = {
        "_id": payload.get("_id") or f"D-{uuid.uuid4().hex[:8]}",
        "nom": nom,
        "type": payload.get("type", "acte"),
        "chemin_fichier": chemin,
        "personne_id": payload.get("personne_id"),
        "famille_id": payload.get("famille_id"),
        "date_ajout": _now_iso(),
    }
    db.documents.insert_one(doc)
    return JsonResponse(doc, status=201)
