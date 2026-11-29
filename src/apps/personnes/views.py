"""Vues REST pour la gestion des personnes, recherche (Q6) et liens familiaux."""
import json
import uuid
from datetime import datetime, timezone
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from services.mongodb import get_db
from services.neo4j import get_neo4j_driver
from services.outbox import enregistrer_evenement, traiter_evenement


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@csrf_exempt
@require_http_methods(["GET", "POST"])
def personnes_list_create(request):
    """
    GET /api/personnes/?nom=...&prenom=...&lieu=...&famille_id=... (Requête Q6)
    POST /api/personnes/ : crée une personne dans MongoDB + Outbox -> Neo4j.
    """
    db = get_db()

    if request.method == "GET":
        filtre: dict = {"statut": "actif"}
        if nom := request.GET.get("nom"):
            filtre["nom"] = {"$regex": f"^{nom}", "$options": "i"}
        if prenom := request.GET.get("prenom"):
            filtre["prenom"] = {"$regex": f"^{prenom}", "$options": "i"}
        if lieu := request.GET.get("lieu"):
            filtre["lieu_naissance"] = {"$regex": lieu, "$options": "i"}
        if famille_id := request.GET.get("famille_id"):
            filtre["famille_id"] = famille_id

        limit = min(int(request.GET.get("limit", 20)), 100)
        skip = max(int(request.GET.get("skip", 0)), 0)

        total = db.personnes.count_documents(filtre)
        items = list(db.personnes.find(filtre).skip(skip).limit(limit))
        return JsonResponse({"total": total, "limit": limit, "skip": skip, "items": items})

    # POST : création d'une personne
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    nom = (payload.get("nom") or "").strip()
    prenom = (payload.get("prenom") or "").strip()
    if not nom or not prenom:
        return JsonResponse({"error": "Les champs 'nom' et 'prenom' sont obligatoires"}, status=400)

    date_naiss = payload.get("date_naissance")
    annee_naiss = payload.get("annee_naissance")
    if annee_naiss is None and isinstance(date_naiss, str) and len(date_naiss) >= 4 and date_naiss[:4].isdigit():
        annee_naiss = int(date_naiss[:4])

    now = _now_iso()
    personne = {
        "_id": payload.get("_id") or f"P-{uuid.uuid4().hex[:8]}",
        "nom": nom,
        "prenom": prenom,
        "sexe": payload.get("sexe", "M"),
        "date_naissance": date_naiss,
        "annee_naissance": annee_naiss,
        "lieu_naissance": payload.get("lieu_naissance"),
        "date_deces": payload.get("date_deces"),
        "lieu_deces": payload.get("lieu_deces"),
        "biographie": payload.get("biographie", ""),
        "famille_id": payload.get("famille_id"),
        "version": 1,
        "statut": "actif",
        "fusionnee_dans": None,
        "date_creation": now,
        "date_maj": now,
    }
    db.personnes.insert_one(personne)

    evt = enregistrer_evenement("PERSONNE_CREEE", personne)
    if payload.get("sync", True):
        traiter_evenement(evt)

    return JsonResponse(personne, status=201)


@csrf_exempt
@require_http_methods(["GET", "PATCH"])
def personne_detail_update(request, personne_id: str):
    """
    GET /api/personnes/<personne_id>/ : fiche complète (MongoDB) + liens directs (Neo4j).
    PATCH /api/personnes/<personne_id>/ : mise à jour avec verrouillage optimiste (version).
    """
    db = get_db()

    if request.method == "GET":
        personne = db.personnes.find_one({"_id": personne_id})
        if not personne:
            return JsonResponse({"error": "Personne introuvable"}, status=404)

        driver = get_neo4j_driver()
        with driver.session() as session:
            rec = session.run(
                """
                MATCH (p:Personne {id: $id})
                OPTIONAL MATCH (par:Personne)-[:PARENT_DE]->(p)
                OPTIONAL MATCH (p)-[:PARENT_DE]->(enf:Personne)
                OPTIONAL MATCH (p)-[:MARIE_A]-(conj:Personne)
                RETURN collect(DISTINCT {id: par.id, nom: par.nom, prenom: par.prenom}) AS parents,
                       collect(DISTINCT {id: enf.id, nom: enf.nom, prenom: enf.prenom}) AS enfants,
                       collect(DISTINCT {id: conj.id, nom: conj.nom, prenom: conj.prenom}) AS conjoints
                """,
                id=personne_id,
            ).single()

        personne["liens"] = {
            "parents": [x for x in (rec["parents"] if rec else []) if x["id"] is not None],
            "enfants": [x for x in (rec["enfants"] if rec else []) if x["id"] is not None],
            "conjoints": [x for x in (rec["conjoints"] if rec else []) if x["id"] is not None],
        }
        return JsonResponse(personne)

    # PATCH : mise à jour avec contrôle de version optimiste
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    champs_autorises = {
        "nom", "prenom", "sexe", "date_naissance", "annee_naissance",
        "lieu_naissance", "date_deces", "lieu_deces", "biographie", "famille_id",
    }
    updates = {k: v for k, v in payload.items() if k in champs_autorises}
    if not updates:
        return JsonResponse({"error": "Aucun champ modifiable fourni"}, status=400)

    updates["date_maj"] = _now_iso()
    filtre: dict = {"_id": personne_id, "statut": "actif"}
    if "version" in payload:
        filtre["version"] = int(payload["version"])

    maj = db.personnes.find_one_and_update(
        filtre,
        {"$set": updates, "$inc": {"version": 1}},
        return_document=True,
    )
    if not maj:
        existe = db.personnes.find_one({"_id": personne_id})
        if not existe:
            return JsonResponse({"error": "Personne introuvable"}, status=404)
        return JsonResponse(
            {"error": "Conflit de version optimiste : la fiche a été modifiée entre-temps"},
            status=409,
        )

    evt = enregistrer_evenement("PERSONNE_MODIFIEE", maj)
    traiter_evenement(evt)
    return JsonResponse(maj)


@csrf_exempt
@require_http_methods(["POST"])
def creer_relation(request):
    """
    POST /api/personnes/relations/ : crée une relation PARENT_DE ou MARIE_A dans Neo4j.
    Body attendu : {"type": "PARENT_DE" | "MARIE_A", "source_id": "...", "cible_id": "...", "date_union": "..."}
    """
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    rtype = payload.get("type")
    source_id = payload.get("source_id")
    cible_id = payload.get("cible_id")

    if rtype not in ("PARENT_DE", "MARIE_A") or not source_id or not cible_id:
        return JsonResponse(
            {"error": "Paramètres requis : type ('PARENT_DE'|'MARIE_A'), source_id, cible_id"},
            status=400,
        )
    if source_id == cible_id:
        return JsonResponse({"error": "Une personne ne peut pas être liée à elle-même"}, status=400)

    db = get_db()
    if db.personnes.count_documents({"_id": {"$in": [source_id, cible_id]}, "statut": "actif"}) < 2:
        return JsonResponse({"error": "Une des deux personnes est introuvable ou inactive"}, status=404)

    if rtype == "PARENT_DE":
        evt = enregistrer_evenement("RELATION_PARENT_CREEE", {"parent_id": source_id, "enfant_id": cible_id})
    else:
        evt = enregistrer_evenement(
            "RELATION_MARIAGE_CREEE",
            {"personne_1_id": source_id, "personne_2_id": cible_id, "date_union": payload.get("date_union", "")},
        )

    ok = traiter_evenement(evt)
    if not ok:
        return JsonResponse({"error": "Échec de création de la relation dans Neo4j"}, status=500)

    return JsonResponse({"ok": True, "type": rtype, "source_id": source_id, "cible_id": cible_id}, status=201)
