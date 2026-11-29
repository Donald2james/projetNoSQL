"""
Vues REST pour les 4 traitements analytiques (Exigence E6 - P19).
1. Taille moyenne des familles par tranche générationnelle (MongoDB)
2. Profondeur des arbres généalogiques par famille (Neo4j)
3. Nombre de récits par région (MongoDB)
4. Répartition des récits par type et langue (MongoDB)
"""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from services.mongodb import get_db
from services.neo4j import get_neo4j_driver


@require_http_methods(["GET"])
def analytique_global(request):
    """GET /api/analytique/ : exécute et retourne les 4 traitements analytiques E6."""
    db = get_db()
    driver = get_neo4j_driver()

    # 1. Taille moyenne des familles par génération (via tranches de 25 ans sur annee_naissance)
    pipeline_gen = [
        {"$match": {"statut": "actif", "annee_naissance": {"$ne": None}}},
        {
            "$addFields": {
                "generation": {
                    "$switch": {
                        "branches": [
                            {"case": {"$lt": ["$annee_naissance", 1895]}, "then": "G1 (<1895)"},
                            {"case": {"$lt": ["$annee_naissance", 1920]}, "then": "G2 (1895-1919)"},
                            {"case": {"$lt": ["$annee_naissance", 1945]}, "then": "G3 (1920-1944)"},
                            {"case": {"$lt": ["$annee_naissance", 1970]}, "then": "G4 (1945-1969)"},
                            {"case": {"$lt": ["$annee_naissance", 1995]}, "then": "G5 (1970-1994)"},
                        ],
                        "default": "G6 (>=1995)",
                    }
                }
            }
        },
        {"$group": {"_id": {"gen": "$generation", "fam": "$famille_id"}, "taille": {"$sum": 1}}},
        {"$group": {"_id": "$_id.gen", "taille_moyenne_famille": {"$avg": "$taille"}, "total_personnes": {"$sum": "$taille"}}},
        {"$sort": {"_id": 1}},
    ]
    taille_par_gen = [
        {
            "generation": r["_id"],
            "taille_moyenne_famille": round(r["taille_moyenne_famille"], 2),
            "total_personnes": r["total_personnes"],
        }
        for r in db.personnes.aggregate(pipeline_gen)
    ]

    # 2. Profondeur des arbres généalogiques (échantillon sur les 50 premières familles dans Neo4j)
    with driver.session() as session:
        prof_rows = list(
            session.run(
                """
                MATCH (f:Famille)
                WITH f ORDER BY f.id LIMIT 50
                MATCH (racine:Personne)-[:APPARTIENT_A]->(f)
                WHERE NOT (:Personne)-[:PARENT_DE]->(racine)
                MATCH path = (racine)-[:PARENT_DE*1..10]->(desc:Personne)
                WITH f.id AS famille_id, max(length(path)) + 1 AS profondeur
                RETURN avg(profondeur) AS profondeur_moyenne,
                       max(profondeur) AS profondeur_max,
                       min(profondeur) AS profondeur_min,
                       count(famille_id) AS familles_analysees
                """
            )
        )
    prof_data = dict(prof_rows[0]) if prof_rows else {}
    if "profondeur_moyenne" in prof_data and prof_data["profondeur_moyenne"] is not None:
        prof_data["profondeur_moyenne"] = round(prof_data["profondeur_moyenne"], 2)

    # 3. Récits par région (MongoDB)
    pipeline_regions = [
        {"$group": {"_id": "$region", "nombre_recits": {"$sum": 1}}},
        {"$sort": {"nombre_recits": -1}},
    ]
    recits_par_region = [
        {"region": r["_id"] or "Non précisée", "nombre_recits": r["nombre_recits"]}
        for r in db.recits.aggregate(pipeline_regions)
    ]

    # 4. Récits par type et par langue (MongoDB)
    pipeline_types = [
        {"$group": {"_id": {"type": "$type", "langue": "$langue"}, "nombre": {"$sum": 1}}},
        {"$sort": {"nombre": -1}},
        {"$limit": 15},
    ]
    recits_par_type_langue = [
        {"type": r["_id"]["type"], "langue": r["_id"]["langue"], "nombre": r["nombre"]}
        for r in db.recits.aggregate(pipeline_types)
    ]

    return JsonResponse({
        "A1_taille_moyenne_par_generation": taille_par_gen,
        "A2_profondeur_arbres_neo4j": prof_data,
        "A3_recits_par_region": recits_par_region,
        "A4_recits_par_type_et_langue": recits_par_type_langue,
    })
