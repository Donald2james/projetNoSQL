# P19 – Backend Laravel (Migration de Django vers Laravel)

Ce dossier contient la migration complète de l'API REST Django (`src/`) vers **Laravel 12 (PHP 8.3)** en conservant exactement la même logique métier, les mêmes bases de données (**MongoDB** en replica set et **Neo4j 5**) et les mêmes contrats d'API.

## Correspondance Django → Laravel

| Couche Django (`src/`) | Équivalent Laravel (`laravel/`) |
|---|---|
| `services/mongodb.py` | `app/Services/MongoService.php` (driver `mongodb/mongodb`) |
| `services/neo4j.py` | `app/Services/Neo4jService.php` (client Bolt `laudis/neo4j-php-client`) |
| `services/outbox.py` | `app/Services/OutboxService.php` (Transactional Outbox MongoDB → Neo4j) |
| `config/urls.py` (`api_index`, `health_check`) | `app/Http/Controllers/Api/SystemController.php` + `routes/api.php` |
| `apps/familles/views.py` | `app/Http/Controllers/Api/FamilleController.php` |
| `apps/personnes/views.py` | `app/Http/Controllers/Api/PersonneController.php` |
| `apps/genealogie/views.py` | `app/Http/Controllers/Api/GenealogieController.php` (Q1, Q2, Q3, Q4, Q8) |
| `apps/patrimoine/views.py` | `app/Http/Controllers/Api/PatrimoineController.php` (Q5) |
| `apps/doublons/views.py` | `app/Http/Controllers/Api/DoublonController.php` (Q7 + verrouillage optimiste E5) |
| `apps/synchronisation/views.py` | `app/Http/Controllers/Api/SynchronisationController.php` |
| `apps/analytique/views.py` | `app/Http/Controllers/Api/AnalytiqueController.php` (E6) |
| `tests/test_p19.py` | `tests/Feature/P19ApiTest.php` |

## Démarrage (Docker recommandé — inclut `ext-mongodb` et PHP 8.3)

Les conteneurs MongoDB (`p19_mongo1..3`) et Neo4j (`p19_neo4j`) doivent être démarrés depuis la racine du dépôt (`docker compose up -d`).

```powershell
cd laravel
docker compose up -d --build
```

L'API Laravel est accessible sur **`http://localhost:8001/`** et **`http://localhost:8001/api/`**.

## Exécution des tests automatisés

```powershell
docker exec p19_laravel_api php artisan test tests/Feature/P19ApiTest.php
```
