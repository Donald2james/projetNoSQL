"""
Script de chargement initial (seed) dans MongoDB et Neo4j.
Utilise le générateur reproductible (data/generator.py) et insère par lots.
"""
import argparse
import sys
import time
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "src"))

load_dotenv(PROJECT_ROOT / ".env")

from data.generator import generer_donnees
from services.mongodb import get_db
from services.neo4j import get_neo4j_driver, close_neo4j_driver

BATCH_SIZE = 2000


def _chunks(items: list, size: int):
    """Découpe une liste en lots de taille fixe."""
    for i in range(0, len(items), size):
        yield items[i : i + size]


def charger_mongodb(donnees: dict, reset: bool = True) -> None:
    """Insère les familles, personnes et récits par lots dans MongoDB."""
    db = get_db()
    if reset:
        for col in ("familles", "personnes", "recits", "documents", "doublons", "evenements"):
            db[col].delete_many({})

    for lot in _chunks(donnees["familles"], BATCH_SIZE):
        db.familles.insert_many(lot, ordered=False)

    for lot in _chunks(donnees["personnes"], BATCH_SIZE):
        db.personnes.insert_many(lot, ordered=False)

    for lot in _chunks(donnees["recits"], BATCH_SIZE):
        db.recits.insert_many(lot, ordered=False)

    print(
        f"[MongoDB] Chargé : {len(donnees['familles'])} familles, "
        f"{len(donnees['personnes'])} personnes, {len(donnees['recits'])} récits."
    )


def charger_neo4j(donnees: dict, reset: bool = True) -> None:
    """Insère les nœuds et relations par lots dans Neo4j via UNWIND."""
    driver = get_neo4j_driver()
    with driver.session() as session:
        if reset:
            # Suppression par lots pour éviter de saturer la mémoire Neo4j
            while True:
                res = session.run(
                    "MATCH (n) WITH n LIMIT 10000 DETACH DELETE n RETURN count(n) AS deleted"
                ).single()
                if not res or res["deleted"] == 0:
                    break

        # 1. Nœuds Famille
        for lot in _chunks(donnees["familles"], BATCH_SIZE):
            rows = [{"id": f["_id"], "nom": f["nom"], "region": f["region"]} for f in lot]
            session.run(
                """
                UNWIND $rows AS row
                MERGE (f:Famille {id: row.id})
                SET f.nom = row.nom, f.region = row.region
                """,
                rows=rows,
            )

        # 2. Nœuds Personne
        for lot in _chunks(donnees["personnes"], BATCH_SIZE):
            rows = [
                {
                    "id": p["_id"],
                    "nom": p["nom"],
                    "prenom": p["prenom"],
                    "sexe": p["sexe"],
                    "annee_naissance": p["annee_naissance"],
                    "version": p["version"],
                    "statut": p["statut"],
                }
                for p in lot
            ]
            session.run(
                """
                UNWIND $rows AS row
                MERGE (p:Personne {id: row.id})
                SET p.nom = row.nom,
                    p.prenom = row.prenom,
                    p.sexe = row.sexe,
                    p.annee_naissance = row.annee_naissance,
                    p.version = row.version,
                    p.statut = row.statut
                """,
                rows=rows,
            )

        # 3. Relations APPARTIENT_A
        for lot in _chunks(donnees["relations_famille"], BATCH_SIZE):
            rows = [{"pid": pid, "fid": fid} for pid, fid in lot]
            session.run(
                """
                UNWIND $rows AS row
                MATCH (p:Personne {id: row.pid}), (f:Famille {id: row.fid})
                MERGE (p)-[:APPARTIENT_A]->(f)
                """,
                rows=rows,
            )

        # 4. Relations PARENT_DE
        for lot in _chunks(donnees["relations_parent"], BATCH_SIZE):
            rows = [{"parent_id": par, "enfant_id": enf} for par, enf in lot]
            session.run(
                """
                UNWIND $rows AS row
                MATCH (par:Personne {id: row.parent_id}), (enf:Personne {id: row.enfant_id})
                MERGE (par)-[:PARENT_DE]->(enf)
                """,
                rows=rows,
            )

        # 5. Relations MARIE_A
        for lot in _chunks(donnees["relations_mariage"], BATCH_SIZE):
            rows = [{"p1": p1, "p2": p2, "date_union": d} for p1, p2, d in lot]
            session.run(
                """
                UNWIND $rows AS row
                MATCH (a:Personne {id: row.p1}), (b:Personne {id: row.p2})
                MERGE (a)-[:MARIE_A {date_union: row.date_union}]->(b)
                """,
                rows=rows,
            )

    close_neo4j_driver()
    print(
        f"[Neo4j] Chargé : {len(donnees['personnes'])} Personne, "
        f"{len(donnees['familles'])} Famille, "
        f"{len(donnees['relations_parent'])} PARENT_DE, "
        f"{len(donnees['relations_mariage'])} MARIE_A."
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Chargement initial des données P19")
    parser.add_argument("--personnes", type=int, default=50000, help="Nombre de personnes (défaut: 50000)")
    parser.add_argument("--recits", type=int, default=10000, help="Nombre de récits (défaut: 10000)")
    parser.add_argument("--seed", type=int, default=42, help="Graine aléatoire fixe (défaut: 42)")
    args = parser.parse_args()

    t0 = time.perf_counter()
    print(f"Génération de {args.personnes} personnes et {args.recits} récits (seed={args.seed})...")
    donnees = generer_donnees(
        nb_personnes=args.personnes,
        nb_recits=args.recits,
        seed=args.seed,
    )
    t1 = time.perf_counter()
    print(f"Génération terminée en {t1 - t0:.2f} s.")

    charger_mongodb(donnees, reset=True)
    t2 = time.perf_counter()
    print(f"MongoDB chargé en {t2 - t1:.2f} s.")

    charger_neo4j(donnees, reset=True)
    t3 = time.perf_counter()
    print(f"Neo4j chargé en {t3 - t2:.2f} s. Total : {t3 - t0:.2f} s.")


if __name__ == "__main__":
    main()
