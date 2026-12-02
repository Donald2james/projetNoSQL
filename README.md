# P19 – Généalogie : familles et patrimoine oral

Projet universitaire **IFT533 – Bases de données non structurées (NoSQL)** (Université de Ngaoundéré, IUT, Licence 3 Génie Logiciel).

## 1. Objectif et choix techniques

L'application permet de reconstituer et consulter des arbres généalogiques, de gérer les liens familiaux, de détecter/fusionner les doublons et de conserver les récits, contes, chants et témoignages du patrimoine oral.

* **Neo4j 5** *(base graphe principale)* : gestion du graphe de parenté (`PARENT_DE`, `MARIE_A`, `APPARTIENT_A`) et traversées de longueur variable.
* **MongoDB 8.0** *(jeu de répliques `rs0` à 3 nœuds)* : stockage des fiches personnes, familles, récits, documents, doublons et événements de synchronisation (*Transactional Outbox*).
* **Backend REST** : **Laravel 12 (PHP 8.3)** dans [`laravel/`](laravel/), utilisant `mongodb/mongodb` (`ext-mongodb`) et `laudis/neo4j-php-client` (protocole Bolt).
* **Frontend Web** : **React** dans [`frontend/`](frontend/), compilé et servi directement par Laravel sur **`http://localhost:8001/`**.

Voir le détail de la modélisation et la comparaison avec le relationnel dans [docs/modele/modele_donnees.md](docs/modele/modele_donnees.md).

## 2. Les 8 requêtes métier (E2) et fonctionnalités

1. **Q1** : Ascendants d'une personne sur *N* générations *(Neo4j)*
2. **Q2** : Descendants d'une personne *(Neo4j)*
3. **Q3** : Cousins au degré *N* d'une personne *(Neo4j)*
4. **Q4** : Ancêtre commun le plus proche entre deux personnes *(Neo4j)*
5. **Q5** : Récits et patrimoine oral d'une famille + recherche plein texte *(MongoDB)*
6. **Q6** : Recherche multicritère de personnes *(MongoDB)*
7. **Q7** : Détection des doublons potentiels *(MongoDB + Neo4j)* + fusion avec verrouillage optimiste *(E5)*
8. **Q8** : Lien de parenté le plus court entre deux personnes *(Neo4j)*
* **E6** : 4 traitements analytiques (taille moyenne par génération, profondeur des arbres Neo4j, récits par région, récits par type et langue).

## 3. Interfaces Web disponibles (`http://localhost:8001/`)

* **Tableau de bord** (`/`) : santé des services (`Laravel`, `MongoDB rs0`, `Neo4j`), état & reprise Outbox, analytique **E6**.
* **Familles** (`/familles`) : recherche, création et fiche détaillée avec compteurs membres/récits.
* **Personnes** (`/personnes`) : recherche multicritère **Q6**, fiche + liens Neo4j, édition optimiste **E5** et création de relations.
* **Arbre & Graphe** (`/genealogie`) : requêtes **Q1–Q4** et **Q8** avec visualisation SVG interactive.
* **Patrimoine oral** (`/patrimoine`) : récits **Q5**, recherche plein texte et documents d'archives.
* **Doublons** (`/doublons`) : détection **Q7** et fusion sécurisée **E5**.
* **Base MongoDB** (`/explorateur`) : explorateur visuel des collections, index et documents JSON (type phpMyAdmin) + lien direct vers **Neo4j Browser**.

## 4. Prérequis et lancement rapide (Windows PowerShell)

* **Docker Desktop** démarré
* **Python 3.10+** *(uniquement pour les scripts d'initialisation/chargement `init.py`, `seed.py`, `bench.py`, `panne.py`)*

```powershell
# 1. Créer les fichiers de configuration à partir des modèles
Copy-Item .env.example .env
Copy-Item laravel\.env.example laravel\.env
# -> Renseigner les mêmes mots de passe MongoDB et Neo4j dans .env et laravel\.env

# 2. Démarrer les bases (MongoDB 3 nœuds + Neo4j 5)
docker compose up -d

# 3. Initialiser les index et charger les données initiales (500 familles, 50 000 personnes, 10 000 récits)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python scripts/init.py
python scripts/seed.py

# 4. Construire et démarrer le backend Laravel (qui sert aussi le frontend React)
cd laravel
docker build --network=host -t p19-laravel-api .
docker compose up -d
docker exec p19_laravel_api composer install --no-interaction
docker exec p19_laravel_api php artisan key:generate --force
```

### Accès aux interfaces

* **Application Web + Explorateur MongoDB** : <http://localhost:8001/>
* **Index de l'API REST** : <http://localhost:8001/api>
* **Santé des services** : <http://localhost:8001/api/health>
* **Neo4j Browser** : <http://localhost:7474/>

### Tests automatisés Laravel

```powershell
docker exec p19_laravel_api php artisan test tests/Feature/P19ApiTest.php
```

*(Optionnel — développement React avec rechargement à chaud sur `http://localhost:3000` : `cd frontend; npm install; npm start`, proxy configuré vers `http://localhost:8001`.)*

## 5. Structure du dépôt

* `laravel/` : application backend **Laravel 12** (`app/Services/`, `app/Http/Controllers/Api/`, `routes/api.php`, `tests/Feature/P19ApiTest.php`, `public/` contenant le build React)
* `frontend/` : code source **React** (`src/pages/`, `src/api.js`, `src/App.js`)
* `data/` : générateur de données fictives reproductible
* `scripts/` : `init.py`, `seed.py`, `bench.py`, `panne.py`, `demo.sh`
* `docs/` : modèle de données, rapport et présentation
* `src/` & `tests/` : implémentation de référence initiale Django (migrée vers `laravel/`)

## 6. Auteurs & Déclaration IA

* **Auteurs** : *DONALD JAMES* & *[Nom Prénom du binôme]* (Université de Ngaoundéré, IUT – L3 Génie Logiciel)
* **Licence** : [MIT](LICENSE)
* **Utilisation d'outils d'IA** : Des outils d'assistance par IA ont été utilisés pour la structuration du code, la migration Django → Laravel, la génération de l'interface React et la rédaction documentaire ; chaque membre du binôme maîtrise l'ensemble du code produit.
