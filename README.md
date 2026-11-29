# P19 – Généalogie : familles et patrimoine oral

Projet universitaire **IFT533 – Bases de données non structurées (NoSQL)** (Université de Ngaoundéré, IUT, Licence 3 Génie Logiciel).

## 1. Objectif et choix des bases

L'application permet de reconstituer et consulter des arbres généalogiques, de gérer les liens familiaux et de conserver les récits, contes, chants et témoignages du patrimoine oral.

* **Neo4j 5** (base principale — graphe) : gestion du graphe de parenté (`PARENT_DE`, `MARIE_A`, `APPARTIENT_A`) et traversées de longueur variable.
* **MongoDB 8.0** (base secondaire — jeu de répliques `rs0` à 3 nœuds) : stockage des fiches personnes, familles, récits, documents, doublons et événements de synchronisation (*Outbox*).
* **Backend** : Python / Django (`src/`), PyMongo et Neo4j Python Driver.

Voir le détail de la modélisation et la comparaison avec le relationnel dans [docs/modele/modele_donnees.md](docs/modele/modele_donnees.md).

## 2. Les 8 requêtes métier (E2)

1. **Q1** : Ascendants d'une personne sur 4 générations *(Neo4j)*
2. **Q2** : Descendants d'une personne *(Neo4j)*
3. **Q3** : Cousins au degré *N* d'une personne *(Neo4j)*
4. **Q4** : Ancêtre commun le plus proche entre deux personnes *(Neo4j)*
5. **Q5** : Récits et patrimoine oral d'une famille *(MongoDB)*
6. **Q6** : Recherche multicritère de personnes *(MongoDB)*
7. **Q7** : Détection des doublons potentiels *(MongoDB + Neo4j)*
8. **Q8** : Lien de parenté le plus court entre deux personnes *(Neo4j)*

## 3. Prérequis et lancement rapide (Windows PowerShell)

* **Docker Desktop** démarré
* **Python 3.10+**

```powershell
# 1. Copier le fichier de variables d'environnement et l'adapter si besoin
Copy-Item .env.example .env

# 2. Démarrer les bases (MongoDB 3 nœuds + Neo4j 5)
docker compose up -d

# 3. Activer l'environnement virtuel et installer les dépendances
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt

# 4. Initialiser les contraintes et index
python scripts/init.py

# 5. Vérifier le serveur Django
python src/manage.py runserver
```

## 4. Structure du dépôt

* `src/` : code source Django (`config/`, `services/`, `apps/`)
* `data/` : générateur de données fictives reproductible
* `scripts/` : `init.py`, `seed.py`, `bench.py`, `panne.py`, `demo.sh`
* `tests/` : tests automatisés
* `docs/` : modèle de données, rapport et présentation
