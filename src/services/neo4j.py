"""
Service de connexion à Neo4j via le driver officiel Python.
Gère un driver singleton réutilisable par l'ensemble de l'application Django.
"""
import os
from neo4j import GraphDatabase, Driver

_driver: Driver | None = None


def get_neo4j_driver() -> Driver:
    """Retourne l'instance unique du driver Neo4j configurée via .env."""
    global _driver
    if _driver is None:
        uri = os.getenv("NEO4J_URI")
        user = os.getenv("NEO4J_USER")
        password = os.getenv("NEO4J_PASSWORD")
        if not all([uri, user, password]):
            raise RuntimeError("NEO4J_URI, NEO4J_USER ou NEO4J_PASSWORD manquant dans .env")
        _driver = GraphDatabase.driver(uri, auth=(user, password))
    return _driver


def close_neo4j_driver() -> None:
    """Ferme proprement le driver Neo4j."""
    global _driver
    if _driver is not None:
        _driver.close()
        _driver = None


def ping_neo4j() -> dict:
    """Vérifie la connectivité à Neo4j avec une requête Cypher simple."""
    driver = get_neo4j_driver()
    driver.verify_connectivity()
    with driver.session() as session:
        record = session.run("RETURN 1 AS ok").single()
    return {"ok": bool(record and record["ok"] == 1)}
