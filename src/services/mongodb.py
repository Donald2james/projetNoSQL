"""
Service de connexion à MongoDB via PyMongo.
Gère un client singleton réutilisable par l'ensemble de l'application Django.
"""
import os
from pymongo import MongoClient
from pymongo.database import Database

_client: MongoClient | None = None


def get_mongo_client() -> MongoClient:
    """Retourne l'instance unique du client MongoDB configurée via .env."""
    global _client
    if _client is None:
        mongo_uri = os.getenv("MONGO_URI")
        if not mongo_uri:
            raise RuntimeError("MONGO_URI est manquant dans le fichier .env")
        _client = MongoClient(mongo_uri, serverSelectionTimeoutMS=5000)
    return _client


def get_db() -> Database:
    """Retourne la base de données MongoDB du projet."""
    db_name = os.getenv("MONGO_DB_NAME", "genealogie_db")
    return get_mongo_client()[db_name]


def ping_mongodb() -> dict:
    """Vérifie la connectivité à MongoDB et l'état du jeu de répliques."""
    client = get_mongo_client()
    client.admin.command("ping")
    hello = client.admin.command("hello")
    return {
        "ok": True,
        "setName": hello.get("setName"),
        "isWritablePrimary": hello.get("isWritablePrimary"),
        "hosts": hello.get("hosts", []),
    }
