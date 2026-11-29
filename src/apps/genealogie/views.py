"""Vues REST pour les requêtes généalogiques en graphe Neo4j (Q1, Q2, Q3, Q4, Q8)."""
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods

from services.neo4j import get_neo4j_driver


def _borne_entier(val: str | None, defaut: int, mini: int, maxi: int) -> int:
    try:
        n = int(val) if val is not None else defaut
    except ValueError:
        return defaut
    return max(mini, min(n, maxi))


@require_http_methods(["GET"])
def ascendants(request, personne_id: str):
    """Q1 : Ascendants d'une personne sur N générations (4 par défaut)."""
    generations = _borne_entier(request.GET.get("generations"), 4, 1, 10)
    driver = get_neo4j_driver()
    query = f"""
    MATCH path = (anc:Personne)-[:PARENT_DE*1..{generations}]->(p:Personne {{id: $id}})
    WHERE anc.statut = 'actif'
    WITH anc, min(length(path)) AS generation
    RETURN anc.id AS id, anc.nom AS nom, anc.prenom AS prenom,
           anc.sexe AS sexe, anc.annee_naissance AS annee_naissance,
           generation
    ORDER BY generation ASC, anc.annee_naissance ASC
    """
    with driver.session() as session:
        rows = [dict(r) for r in session.run(query, id=personne_id)]
    return JsonResponse({"personne_id": personne_id, "generations": generations, "total": len(rows), "items": rows})


@require_http_methods(["GET"])
def descendants(request, personne_id: str):
    """Q2 : Descendants d'une personne sur N générations (6 par défaut)."""
    generations = _borne_entier(request.GET.get("generations"), 6, 1, 10)
    driver = get_neo4j_driver()
    query = f"""
    MATCH path = (p:Personne {{id: $id}})-[:PARENT_DE*1..{generations}]->(desc:Personne)
    WHERE desc.statut = 'actif'
    WITH desc, min(length(path)) AS generation
    RETURN desc.id AS id, desc.nom AS nom, desc.prenom AS prenom,
           desc.sexe AS sexe, desc.annee_naissance AS annee_naissance,
           generation
    ORDER BY generation ASC, desc.annee_naissance ASC
    """
    with driver.session() as session:
        rows = [dict(r) for r in session.run(query, id=personne_id)]
    return JsonResponse({"personne_id": personne_id, "generations": generations, "total": len(rows), "items": rows})


@require_http_methods(["GET"])
def cousins(request, personne_id: str):
    """Q3 : Cousins au degré N d'une personne (degre=1 -> cousins germains)."""
    degre = _borne_entier(request.GET.get("degre"), 1, 1, 5)
    sauts = degre + 1
    driver = get_neo4j_driver()
    query = f"""
    MATCH (p:Personne {{id: $id}})<-[:PARENT_DE*{sauts}..{sauts}]-(anc:Personne)-[:PARENT_DE*{sauts}..{sauts}]->(cousin:Personne)
    WHERE cousin.id <> p.id
      AND cousin.statut = 'actif'
      AND NOT (p)<-[:PARENT_DE*1..{degre}]-(:Personne)-[:PARENT_DE*1..{degre}]->(cousin)
    RETURN DISTINCT cousin.id AS id, cousin.nom AS nom, cousin.prenom AS prenom,
           cousin.sexe AS sexe, cousin.annee_naissance AS annee_naissance
    ORDER BY cousin.annee_naissance ASC
    LIMIT 100
    """
    with driver.session() as session:
        rows = [dict(r) for r in session.run(query, id=personne_id)]
    return JsonResponse({"personne_id": personne_id, "degre": degre, "total": len(rows), "items": rows})


@require_http_methods(["GET"])
def ancetre_commun(request):
    """Q4 : Ancêtre commun le plus proche entre deux personnes (p1 et p2)."""
    p1 = request.GET.get("p1")
    p2 = request.GET.get("p2")
    if not p1 or not p2:
        return JsonResponse({"error": "Les paramètres 'p1' et 'p2' sont obligatoires"}, status=400)

    driver = get_neo4j_driver()
    query = """
    MATCH path1 = (anc:Personne)-[:PARENT_DE*1..10]->(p1:Personne {id: $p1}),
          path2 = (anc)-[:PARENT_DE*1..10]->(p2:Personne {id: $p2})
    WHERE anc.statut = 'actif'
    WITH anc, min(length(path1)) AS dist1, min(length(path2)) AS dist2
    RETURN anc.id AS id, anc.nom AS nom, anc.prenom AS prenom,
           anc.annee_naissance AS annee_naissance,
           dist1, dist2, (dist1 + dist2) AS distance_totale
    ORDER BY distance_totale ASC, anc.annee_naissance DESC
    LIMIT 5
    """
    with driver.session() as session:
        rows = [dict(r) for r in session.run(query, p1=p1, p2=p2)]
    return JsonResponse({"p1": p1, "p2": p2, "ancetres_communs": rows})


@require_http_methods(["GET"])
def lien_parente(request):
    """Q8 : Plus court chemin de parenté entre deux personnes (p1 et p2)."""
    p1 = request.GET.get("p1")
    p2 = request.GET.get("p2")
    if not p1 or not p2:
        return JsonResponse({"error": "Les paramètres 'p1' et 'p2' sont obligatoires"}, status=400)

    driver = get_neo4j_driver()
    query = """
    MATCH path = shortestPath((p1:Personne {id: $p1})-[:PARENT_DE|MARIE_A*..12]-(p2:Personne {id: $p2}))
    RETURN [n IN nodes(path) | {id: n.id, nom: n.nom, prenom: n.prenom}] AS noeuds,
           [r IN relationships(path) | type(r)] AS relations,
           length(path) AS distance
    """
    with driver.session() as session:
        rec = session.run(query, p1=p1, p2=p2).single()

    if not rec:
        return JsonResponse({"p1": p1, "p2": p2, "trouve": False, "distance": None, "noeuds": [], "relations": []})

    return JsonResponse({
        "p1": p1,
        "p2": p2,
        "trouve": True,
        "distance": rec["distance"],
        "noeuds": rec["noeuds"],
        "relations": rec["relations"],
    })
