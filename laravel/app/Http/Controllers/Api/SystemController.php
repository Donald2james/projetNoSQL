<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\Neo4jService;
use Illuminate\Http\JsonResponse;
use Throwable;

class SystemController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly Neo4jService $neo4j,
    ) {}

    public function index(): JsonResponse
    {
        return response()->json([
            'projet' => 'P19 – Généalogie : familles et patrimoine oral',
            'version' => '1.0.0',
            'backend' => 'Laravel (migré depuis Django)',
            'description' => 'API REST – IFT533 NoSQL 2026-2027',
            'routes' => [
                'GET /api/health/' => "Santé de l'application (Laravel + MongoDB + Neo4j)",
                'GET|POST /api/familles/' => 'Liste et création de familles',
                'GET /api/familles/<id>/' => "Détail d'une famille (membres, récits)",
                'GET|POST /api/personnes/' => 'Recherche multicritère (Q6) et création',
                'GET|PATCH /api/personnes/<id>/' => 'Fiche détaillée + verrouillage optimiste (E5)',
                'POST /api/personnes/relations/' => 'Création de relations PARENT_DE ou MARIE_A',
                'GET /api/genealogie/<id>/ascendants/' => 'Q1 – Ascendants (N générations)',
                'GET /api/genealogie/<id>/descendants/' => 'Q2 – Descendants (N générations)',
                'GET /api/genealogie/<id>/cousins/' => 'Q3 – Cousins au degré N',
                'GET /api/genealogie/ancetre-commun/' => 'Q4 – Ancêtre commun le plus proche',
                'GET /api/genealogie/lien/' => 'Q8 – Chemin de parenté le plus court',
                'GET|POST /api/patrimoine/recits/' => 'Q5 – Récits et patrimoine oral',
                'GET /api/patrimoine/recits/<id>/' => "Détail d'un récit avec personnes associées",
                'GET|POST /api/patrimoine/documents/' => 'Documents liés aux personnes/familles',
                'POST /api/doublons/detecter/' => 'Q7 – Détection des doublons',
                'GET /api/doublons/' => 'Liste des doublons détectés',
                'POST /api/doublons/fusionner/' => 'Fusion avec verrouillage optimiste (E5)',
                'GET /api/synchronisation/status/' => 'Statut de la file Outbox',
                'POST /api/synchronisation/run/' => 'Reprise des événements en attente',
                'GET /api/analytique/' => 'E6 – 4 traitements analytiques',
            ],
        ]);
    }

    public function health(): JsonResponse
    {
        $statusCode = 200;
        $result = ['laravel' => ['ok' => true]];

        try {
            $result['mongodb'] = $this->mongo->ping();
        } catch (Throwable $exc) {
            $result['mongodb'] = ['ok' => false, 'error' => $exc->getMessage()];
            $statusCode = 503;
        }

        try {
            $result['neo4j'] = $this->neo4j->ping();
        } catch (Throwable $exc) {
            $result['neo4j'] = ['ok' => false, 'error' => $exc->getMessage()];
            $statusCode = 503;
        }

        return response()->json($result, $statusCode);
    }
}
