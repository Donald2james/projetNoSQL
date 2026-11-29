"""
Script d'initialisation des contraintes et index dans MongoDB et Neo4j.
À exécuter après le démarrage de docker compose.
"""
import sys
from pathlib import Path
from dotenv import load_dotenv
from pymongo import ASCENDING, TEXT

# Permet d'importer les services depuis src/
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"
sys.path.insert(0, str(SRC_DIR))

load_dotenv(PROJECT_ROOT / ".env")

from services.mongodb import get_db
from services.neo4j import get_neo4j_driver, close_neo4j_driver


def init_mongodb_indexes() -> None:
    """Crée les index nécessaires dans les collections MongoDB."""
    db = get_db()

    # Collection personnes
    db.personnes.create_index([("nom", ASCENDING), ("prenom", ASCENDING)], name="idx_personne_nom_prenom")
    db.personnes.create_index([("famille_id", ASCENDING)], name="idx_personne_famille")
    db.personnes.create_index([("statut", ASCENDING)], name="idx_personne_statut")

    # Collection familles
    db.familles.create_index([("nom", ASCENDING)], name="idx_famille_nom")
    db.familles.create_index([("region", ASCENDING)], name="idx_famille_region")

    # Collection recits
    db.recits.create_index([("famille_id", ASCENDING)], name="idx_recit_famille")
    db.recits.create_index([("personnes_associees", ASCENDING)], name="idx_recit_personnes")
    db.recits.create_index([("region", ASCENDING), ("type", ASCENDING)], name="idx_recit_region_type")
    db.recits.create_index([("titre", TEXT), ("contenu", TEXT)], name="idx_recit_texte", default_language="french")

    # Collection documents
    db.documents.create_index([("personne_id", ASCENDING)], name="idx_doc_personne")
    db.documents.create_index([("famille_id", ASCENDING)], name="idx_doc_famille")

    # Collection doublons
    db.doublons.create_index(
        [("personne_1_id", ASCENDING), ("personne_2_id", ASCENDING)],
        unique=True,
        name="idx_doublon_paire_unique",
    )
    db.doublons.create_index([("statut", ASCENDING)], name="idx_doublon_statut")

    # Collection evenements (Outbox)
    db.evenements.create_index([("statut", ASCENDING), ("date_creation", ASCENDING)], name="idx_outbox_statut_date")

    print("[MongoDB] Index créés avec succès.")


def init_neo4j_constraints() -> None:
    """Crée les contraintes d'unicité et index dans Neo4j."""
    driver = get_neo4j_driver()
    queries = [
        "CREATE CONSTRAINT personne_id_unique IF NOT EXISTS FOR (p:Personne) REQUIRE p.id IS UNIQUE",
        "CREATE CONSTRAINT famille_id_unique IF NOT EXISTS FOR (f:Famille) REQUIRE f.id IS UNIQUE",
        "CREATE INDEX personne_nom_prenom IF NOT EXISTS FOR (p:Personne) ON (p.nom, p.prenom)",
        "CREATE INDEX famille_region IF NOT EXISTS FOR (f:Famille) ON (f.region)",
    ]
    with driver.session() as session:
        for query in queries:
            session.run(query)
    close_neo4j_driver()
    print("[Neo4j] Contraintes et index créés avec succès.")


if __name__ == "__main__":
    init_mongodb_indexes()
    init_neo4j_constraints()
