"""
Service Transactional Outbox (collection MongoDB `evenements` -> Neo4j).
Permet d'enregistrer les mutations métier et de les répercuter de façon idempotente dans Neo4j.
"""
import uuid
from datetime import datetime, timezone

from services.mongodb import get_db
from services.neo4j import get_neo4j_driver


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def enregistrer_evenement(type_evenement: str, donnees: dict) -> dict:
    """Enregistre un nouvel événement en attente dans la collection `evenements`."""
    db = get_db()
    evt = {
        "_id": f"EVT-{uuid.uuid4().hex[:12]}",
        "type_evenement": type_evenement,
        "donnees": donnees,
        "statut": "en_attente",
        "tentatives": 0,
        "erreur": None,
        "date_creation": _now_iso(),
        "date_traitement": None,
    }
    db.evenements.insert_one(evt)
    return evt


def appliquer_evenement_neo4j(evt: dict) -> None:
    """Applique un événement dans Neo4j de manière idempotente (MERGE)."""
    driver = get_neo4j_driver()
    etype = evt["type_evenement"]
    d = evt["donnees"]

    with driver.session() as session:
        if etype in ("PERSONNE_CREEE", "PERSONNE_MODIFIEE"):
            session.run(
                """
                MERGE (p:Personne {id: $id})
                SET p.nom = $nom,
                    p.prenom = $prenom,
                    p.sexe = $sexe,
                    p.annee_naissance = $annee_naissance,
                    p.version = $version,
                    p.statut = $statut
                WITH p
                OPTIONAL MATCH (f:Famille {id: $famille_id})
                FOREACH (_ IN CASE WHEN f IS NOT NULL THEN [1] ELSE [] END |
                    MERGE (p)-[:APPARTIENT_A]->(f)
                )
                """,
                id=d["_id"],
                nom=d["nom"],
                prenom=d["prenom"],
                sexe=d.get("sexe", "M"),
                annee_naissance=d.get("annee_naissance"),
                version=d.get("version", 1),
                statut=d.get("statut", "actif"),
                famille_id=d.get("famille_id"),
            )
        elif etype == "FAMILLE_CREEE":
            session.run(
                """
                MERGE (f:Famille {id: $id})
                SET f.nom = $nom, f.region = $region
                """,
                id=d["_id"],
                nom=d["nom"],
                region=d.get("region"),
            )
        elif etype == "RELATION_PARENT_CREEE":
            session.run(
                """
                MATCH (par:Personne {id: $parent_id}), (enf:Personne {id: $enfant_id})
                MERGE (par)-[:PARENT_DE]->(enf)
                """,
                parent_id=d["parent_id"],
                enfant_id=d["enfant_id"],
            )
        elif etype == "RELATION_MARIAGE_CREEE":
            session.run(
                """
                MATCH (a:Personne {id: $p1}), (b:Personne {id: $p2})
                MERGE (a)-[:MARIE_A {date_union: $date_union}]->(b)
                """,
                p1=d["personne_1_id"],
                p2=d["personne_2_id"],
                date_union=d.get("date_union", ""),
            )
        elif etype == "DOUBLON_FUSIONNE":
            src_id = d["source_id"]
            dst_id = d["cible_id"]
            # Transfère les parents de source vers cible
            session.run(
                """
                MATCH (par:Personne)-[r:PARENT_DE]->(src:Personne {id: $src})
                MATCH (dst:Personne {id: $dst})
                WHERE par.id <> dst.id
                MERGE (par)-[:PARENT_DE]->(dst)
                DELETE r
                """,
                src=src_id,
                dst=dst_id,
            )
            # Transfère les enfants de source vers cible
            session.run(
                """
                MATCH (src:Personne {id: $src})-[r:PARENT_DE]->(enf:Personne)
                MATCH (dst:Personne {id: $dst})
                WHERE enf.id <> dst.id
                MERGE (dst)-[:PARENT_DE]->(enf)
                DELETE r
                """,
                src=src_id,
                dst=dst_id,
            )
            # Transfère les mariages et marque source comme fusionnée
            session.run(
                """
                MATCH (src:Personne {id: $src})
                OPTIONAL MATCH (src)-[r:MARIE_A]-(conj:Personne)
                WITH src, collect({rel: r, conj: conj}) AS unions
                MATCH (dst:Personne {id: $dst})
                FOREACH (u IN [x IN unions WHERE x.conj IS NOT NULL AND x.conj.id <> $dst] |
                    MERGE (dst)-[:MARIE_A]->(u.conj)
                    DELETE u.rel
                )
                SET src.statut = 'fusionne', src.fusionnee_dans = $dst
                """,
                src=src_id,
                dst=dst_id,
            )
        else:
            raise ValueError(f"Type d'événement inconnu : {etype}")


def traiter_evenement(evt: dict) -> bool:
    """Traite un événement Outbox et met à jour son statut dans MongoDB."""
    db = get_db()
    try:
        appliquer_evenement_neo4j(evt)
        db.evenements.update_one(
            {"_id": evt["_id"]},
            {
                "$set": {"statut": "traite", "erreur": None, "date_traitement": _now_iso()},
                "$inc": {"tentatives": 1},
            },
        )
        return True
    except Exception as exc:
        db.evenements.update_one(
            {"_id": evt["_id"]},
            {
                "$set": {"statut": "erreur", "erreur": str(exc)},
                "$inc": {"tentatives": 1},
            },
        )
        return False
