"""
Script de mesure avant/après index (Exigence E8).
Mesure :
1. MongoDB (explain executionStats) : recherche d'une personne par nom et prénom.
2. Neo4j (PROFILE) : recherche d'un nœud Personne par nom et prénom.
"""
import sys
from pathlib import Path
from dotenv import load_dotenv
from pymongo import ASCENDING

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "src"))
load_dotenv(PROJECT_ROOT / ".env")

from services.mongodb import get_db
from services.neo4j import get_neo4j_driver, close_neo4j_driver


def benchmark_mongodb_index() -> None:
    """Compare COLLSCAN (sans index) et IXSCAN (avec index) sur 50 000 personnes."""
    db = get_db()
    filtre = {"nom": "Ndi", "prenom": "Chantal"}

    # Suppression temporaire de l'index
    try:
        db.personnes.drop_index("idx_personne_nom_prenom")
    except Exception:
        pass

    sans_idx = db.personnes.find(filtre).explain()["executionStats"]

    # Recréation de l'index
    db.personnes.create_index([("nom", ASCENDING), ("prenom", ASCENDING)], name="idx_personne_nom_prenom")
    avec_idx = db.personnes.find(filtre).explain()["executionStats"]

    print("\n=== [E8 - Mesure 1] MongoDB explain() sur `personnes` (50 000 docs) ===")
    print(
        f"SANS index : temps={sans_idx['executionTimeMillis']} ms | "
        f"docs_examines={sans_idx['totalDocsExamined']} | retournes={sans_idx['nReturned']}"
    )
    print(
        f"AVEC index : temps={avec_idx['executionTimeMillis']} ms | "
        f"docs_examines={avec_idx['totalDocsExamined']} | retournes={avec_idx['nReturned']}"
    )


def benchmark_neo4j_index() -> None:
    """Compare NodeByLabelScan (sans index) et NodeIndexSeek (avec index) via PROFILE."""
    driver = get_neo4j_driver()
    cypher = "PROFILE MATCH (p:Personne {nom: 'Ndi', prenom: 'Chantal'}) RETURN p.id LIMIT 20"

    with driver.session() as session:
        session.run("DROP INDEX personne_nom_prenom IF EXISTS")
        res_sans = session.run(cypher)
        res_sans.consume()
        prof_sans = res_sans.consume().profile
        # Ré-exécute proprement pour lire le profile
        r1 = session.run(cypher)
        list(r1)
        s1 = r1.consume().profile

        session.run("CREATE INDEX personne_nom_prenom IF NOT EXISTS FOR (p:Personne) ON (p.nom, p.prenom)")
        # Attend que l'index soit en ligne
        session.run("CALL db.awaitIndexes(10)")
        r2 = session.run(cypher)
        list(r2)
        s2 = r2.consume().profile

    def _total_db_hits(node: dict) -> int:
        hits = node.get("dbHits", 0)
        for child in node.get("children", []):
            hits += _total_db_hits(child)
        return hits

    print("\n=== [E8 - Mesure 2] Neo4j PROFILE sur `:Personne` (50 000 nœuds) ===")
    print(f"SANS index : dbHits={_total_db_hits(s1)}")
    print(f"AVEC index : dbHits={_total_db_hits(s2)}")
    close_neo4j_driver()


if __name__ == "__main__":
    benchmark_mongodb_index()
    benchmark_neo4j_index()
