<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\Neo4jService;
use Illuminate\Http\JsonResponse;

class AnalytiqueController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly Neo4jService $neo4j,
    ) {}

    public function index(): JsonResponse
    {
        $db = $this->mongo->getDb();

        // 1. Taille moyenne des familles par génération (tranches de 25 ans)
        $pipelineGen = [
            ['$match' => ['statut' => 'actif', 'annee_naissance' => ['$ne' => null]]],
            [
                '$addFields' => [
                    'generation' => [
                        '$switch' => [
                            'branches' => [
                                ['case' => ['$lt' => ['$annee_naissance', 1895]], 'then' => 'G1 (<1895)'],
                                ['case' => ['$lt' => ['$annee_naissance', 1920]], 'then' => 'G2 (1895-1919)'],
                                ['case' => ['$lt' => ['$annee_naissance', 1945]], 'then' => 'G3 (1920-1944)'],
                                ['case' => ['$lt' => ['$annee_naissance', 1970]], 'then' => 'G4 (1945-1969)'],
                                ['case' => ['$lt' => ['$annee_naissance', 1995]], 'then' => 'G5 (1970-1994)'],
                            ],
                            'default' => 'G6 (>=1995)',
                        ],
                    ],
                ],
            ],
            ['$group' => ['_id' => ['gen' => '$generation', 'fam' => '$famille_id'], 'taille' => ['$sum' => 1]]],
            ['$group' => ['_id' => '$_id.gen', 'taille_moyenne_famille' => ['$avg' => '$taille'], 'total_personnes' => ['$sum' => '$taille']]],
            ['$sort' => ['_id' => 1]],
        ];

        $tailleParGen = [];
        foreach ($db->selectCollection('personnes')->aggregate($pipelineGen) as $r) {
            $tailleParGen[] = [
                'generation' => $r['_id'],
                'taille_moyenne_famille' => round((float) $r['taille_moyenne_famille'], 2),
                'total_personnes' => $r['total_personnes'],
            ];
        }

        // 2. Profondeur des arbres généalogiques dans Neo4j (50 premières familles)
        $profData = $this->neo4j->single(
            <<<'CYPHER'
            MATCH (f:Famille)
            WITH f ORDER BY f.id LIMIT 50
            MATCH (racine:Personne)-[:APPARTIENT_A]->(f)
            WHERE NOT (:Personne)-[:PARENT_DE]->(racine)
            MATCH path = (racine)-[:PARENT_DE*1..10]->(desc:Personne)
            WITH f.id AS famille_id, max(length(path)) + 1 AS profondeur
            RETURN avg(profondeur) AS profondeur_moyenne,
                   max(profondeur) AS profondeur_max,
                   min(profondeur) AS profondeur_min,
                   count(famille_id) AS familles_analysees
            CYPHER
        ) ?? [];

        if (isset($profData['profondeur_moyenne']) && $profData['profondeur_moyenne'] !== null) {
            $profData['profondeur_moyenne'] = round((float) $profData['profondeur_moyenne'], 2);
        }

        // 3. Récits par région (MongoDB)
        $recitsParRegion = [];
        foreach ($db->selectCollection('recits')->aggregate([
            ['$group' => ['_id' => '$region', 'nombre_recits' => ['$sum' => 1]]],
            ['$sort' => ['nombre_recits' => -1]],
        ]) as $r) {
            $recitsParRegion[] = [
                'region' => ($r['_id'] ?? null) ?: 'Non précisée',
                'nombre_recits' => $r['nombre_recits'],
            ];
        }

        // 4. Récits par type et par langue (MongoDB)
        $recitsParTypeLangue = [];
        foreach ($db->selectCollection('recits')->aggregate([
            ['$group' => ['_id' => ['type' => '$type', 'langue' => '$langue'], 'nombre' => ['$sum' => 1]]],
            ['$sort' => ['nombre' => -1]],
            ['$limit' => 15],
        ]) as $r) {
            $recitsParTypeLangue[] = [
                'type' => $r['_id']['type'] ?? null,
                'langue' => $r['_id']['langue'] ?? null,
                'nombre' => $r['nombre'],
            ];
        }

        return response()->json([
            'A1_taille_moyenne_par_generation' => $tailleParGen,
            'A2_profondeur_arbres_neo4j' => $profData,
            'A3_recits_par_region' => $recitsParRegion,
            'A4_recits_par_type_et_langue' => $recitsParTypeLangue,
        ]);
    }
}
