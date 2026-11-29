"""
Vues REST pour la détection (Q7 / F4) et la fusion des doublons avec verrouillage optimiste (E5).
"""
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


@require_http_methods(["GET"])
def doublons_list(request):
    """GET /api/doublons/?statut=en_attente&limit=20 : liste les doublons détectés."""
    db = get_db()
    filtre: dict = {}
    if statut := request.GET.get("statut"):
        filtre["statut"] = statut

    limit = min(int(request.GET.get("limit", 20)), 100)
    skip = max(int(request.GET.get("skip", 0)), 0)
    total = db.doublons.count_documents(filtre)
    items = list(db.doublons.find(filtre).sort("score_similarite", -1).skip(skip).limit(limit))
    return JsonResponse({"total": total, "limit": limit, "skip": skip, "items": items})


@csrf_exempt
@require_http_methods(["POST"])
def detecter_doublons(request):
    """
    POST /api/doublons/detecter/ (Requête Q7 / F4) :
    Détecte les personnes actives partageant nom + prénom + année proche (<= 2 ans),
    puis vérifie dans Neo4j si elles ont des parents communs.
    """
    db = get_db()
    driver = get_neo4j_driver()

    # Agrégation MongoDB pour trouver les homonymes actifs dans une même famille
    pipeline = [
        {"$match": {"statut": "actif"}},
        {
            "$group": {
                "_id": {"nom": "$nom", "prenom": "$prenom", "famille_id": "$famille_id"},
                "personnes": {
                    "$push": {
                        "id": "$_id",
                        "annee_naissance": "$annee_naissance",
                    }
                },
                "count": {"$sum": 1},
            }
        },
        {"$match": {"count": {"$gte": 2}}},
    ]

    groupes = list(db.personnes.aggregate(pipeline))
    paires_candidates = []

    for g in groupes:
        pers = g["personnes"]
        for i in range(len(pers)):
            for j in range(i + 1, len(pers)):
                p1, p2 = pers[i], pers[j]
                a1, a2 = p1.get("annee_naissance"), p2.get("annee_naissance")
                if a1 is not None and a2 is not None and abs(a1 - a2) <= 2:
                    id1, id2 = sorted([p1["id"], p2["id"]])
                    paires_candidates.append((id1, id2))

    # Vérification des parents communs dans Neo4j par lot
    nouveaux_ou_maj = 0
    if paires_candidates:
        rows = [{"p1": a, "p2": b} for a, b in paires_candidates]
        with driver.session() as session:
            res = session.run(
                """
                UNWIND $rows AS row
                MATCH (a:Personne {id: row.p1}), (b:Personne {id: row.p2})
                OPTIONAL MATCH (par:Personne)-[:PARENT_DE]->(a), (par)-[:PARENT_DE]->(b)
                RETURN row.p1 AS p1, row.p2 AS p2, count(DISTINCT par) AS parents_communs
                """,
                rows=rows,
            )
            now = _now_iso()
            for r in res:
                parents_communs = r["parents_communs"]
                criteres = ["meme_nom_prenom", "date_proche"]
                score = 0.70
                if parents_communs > 0:
                    criteres.append("parents_communs")
                    score = 0.95

                db.doublons.update_one(
                    {"personne_1_id": r["p1"], "personne_2_id": r["p2"]},
                    {
                        "$setOnInsert": {"_id": f"DBL-{uuid.uuid4().hex[:8]}", "statut": "en_attente"},
                        "$set": {
                            "score_similarite": score,
                            "criteres": criteres,
                            "date_detection": now,
                        },
                    },
                    upsert=True,
                )
                nouveaux_ou_maj += 1

    return JsonResponse({"paires_analysees": len(paires_candidates), "doublons_enregistres": nouveaux_ou_maj})


@csrf_exempt
@require_http_methods(["POST"])
def fusionner_doublons(request):
    """
    POST /api/doublons/fusionner/ (F4 + Concurrence E5 + Cohérence MongoDB/Neo4j) :
    Fusionne `source_id` dans `cible_id` en utilisant un verrouillage optimiste sur `version`.
    Body : {"source_id": "...", "cible_id": "...", "version_source": 1}
    """
    try:
        payload = json.loads(request.body or "{}")
    except json.JSONDecodeError:
        return JsonResponse({"error": "JSON invalide"}, status=400)

    source_id = payload.get("source_id")
    cible_id = payload.get("cible_id")
    version_source = payload.get("version_source")

    if not source_id or not cible_id or version_source is None:
        return JsonResponse(
            {"error": "Paramètres obligatoires : source_id, cible_id, version_source"},
            status=400,
        )
    if source_id == cible_id:
        return JsonResponse({"error": "source_id et cible_id doivent être différents"}, status=400)

    db = get_db()
    cible = db.personnes.find_one({"_id": cible_id, "statut": "actif"})
    if not cible:
        return JsonResponse({"error": "Personne cible introuvable ou inactive"}, status=404)

    # 1. Verrouillage optimiste atomique sur la personne source (E5)
    now = _now_iso()
    source_verrouillee = db.personnes.find_one_and_update(
        {"_id": source_id, "statut": "actif", "version": int(version_source)},
        {
            "$set": {"statut": "fusionne", "fusionnee_dans": cible_id, "date_maj": now},
            "$inc": {"version": 1},
        },
        return_document=True,
    )
    if not source_verrouillee:
        existe = db.personnes.find_one({"_id": source_id})
        if not existe:
            return JsonResponse({"error": "Personne source introuvable"}, status=404)
        return JsonResponse(
            {
                "error": "Conflit de concurrence (E5) : cette personne a déjà été fusionnée ou modifiée",
                "statut_actuel": existe.get("statut"),
                "version_actuelle": existe.get("version"),
            },
            status=409,
        )

    # 2. Réattribution des récits et documents dans MongoDB (cohérence des références)
    db.recits.update_many({"auteur_id": source_id}, {"$set": {"auteur_id": cible_id}})
    db.recits.update_many({"personnes_associees": source_id}, {"$addToSet": {"personnes_associees": cible_id}})
    db.recits.update_many({"personnes_associees": source_id}, {"$pull": {"personnes_associees": source_id}})
    db.documents.update_many({"personne_id": source_id}, {"$set": {"personne_id": cible_id}})

    # Mise à jour de la fiche doublon éventuelle
    id1, id2 = sorted([source_id, cible_id])
    db.doublons.update_many(
        {"$or": [{"personne_1_id": id1, "personne_2_id": id2}, {"personne_1_id": source_id}, {"personne_2_id": source_id}]},
        {"$set": {"statut": "fusionne"}},
    )

    # 3. Propagation dans Neo4j via Transactional Outbox
    evt = enregistrer_evenement("DOUBLON_FUSIONNE", {"source_id": source_id, "cible_id": cible_id})
    traiter_evenement(evt)

    return JsonResponse({
        "ok": True,
        "source_id": source_id,
        "cible_id": cible_id,
        "nouvelle_version_source": source_verrouillee["version"],
    })
