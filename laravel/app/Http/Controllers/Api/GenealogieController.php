<?php

namespace App\Http\Controllers\Api;

use App\Services\Neo4jService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class GenealogieController extends BaseApiController
{
    public function __construct(
        private readonly Neo4jService $neo4j,
    ) {}

    public function ascendants(Request $request, string $personneId): JsonResponse
    {
        $generations = $this->clampInt($request->query('generations'), 4, 1, 10);
        $query = <<<CYPHER
        MATCH path = (anc:Personne)-[:PARENT_DE*1..{$generations}]->(p:Personne {id: \$id})
        WHERE anc.statut = 'actif'
        WITH anc, min(length(path)) AS generation
        RETURN anc.id AS id, anc.nom AS nom, anc.prenom AS prenom,
               anc.sexe AS sexe, anc.annee_naissance AS annee_naissance,
               generation
        ORDER BY generation ASC, anc.annee_naissance ASC
        CYPHER;

        $rows = $this->neo4j->run($query, ['id' => $personneId]);

        return response()->json([
            'personne_id' => $personneId,
            'generations' => $generations,
            'total' => count($rows),
            'items' => $rows,
        ]);
    }

    public function descendants(Request $request, string $personneId): JsonResponse
    {
        $generations = $this->clampInt($request->query('generations'), 6, 1, 10);
        $query = <<<CYPHER
        MATCH path = (p:Personne {id: \$id})-[:PARENT_DE*1..{$generations}]->(desc:Personne)
        WHERE desc.statut = 'actif'
        WITH desc, min(length(path)) AS generation
        RETURN desc.id AS id, desc.nom AS nom, desc.prenom AS prenom,
               desc.sexe AS sexe, desc.annee_naissance AS annee_naissance,
               generation
        ORDER BY generation ASC, desc.annee_naissance ASC
        CYPHER;

        $rows = $this->neo4j->run($query, ['id' => $personneId]);

        return response()->json([
            'personne_id' => $personneId,
            'generations' => $generations,
            'total' => count($rows),
            'items' => $rows,
        ]);
    }

    public function cousins(Request $request, string $personneId): JsonResponse
    {
        $degre = $this->clampInt($request->query('degre'), 1, 1, 5);
        $sauts = $degre + 1;
        $query = <<<CYPHER
        MATCH (p:Personne {id: \$id})<-[:PARENT_DE*{$sauts}..{$sauts}]-(anc:Personne)-[:PARENT_DE*{$sauts}..{$sauts}]->(cousin:Personne)
        WHERE cousin.id <> p.id
          AND cousin.statut = 'actif'
          AND NOT (p)<-[:PARENT_DE*1..{$degre}]-(:Personne)-[:PARENT_DE*1..{$degre}]->(cousin)
        RETURN DISTINCT cousin.id AS id, cousin.nom AS nom, cousin.prenom AS prenom,
               cousin.sexe AS sexe, cousin.annee_naissance AS annee_naissance
        ORDER BY cousin.annee_naissance ASC
        LIMIT 100
        CYPHER;

        $rows = $this->neo4j->run($query, ['id' => $personneId]);

        return response()->json([
            'personne_id' => $personneId,
            'degre' => $degre,
            'total' => count($rows),
            'items' => $rows,
        ]);
    }

    public function ancetreCommun(Request $request): JsonResponse
    {
        $p1 = $request->query('p1');
        $p2 = $request->query('p2');
        if (empty($p1) || empty($p2)) {
            return response()->json(['error' => "Les paramètres 'p1' et 'p2' sont obligatoires"], 400);
        }

        $query = <<<'CYPHER'
        MATCH path1 = (anc:Personne)-[:PARENT_DE*1..10]->(p1:Personne {id: $p1}),
              path2 = (anc)-[:PARENT_DE*1..10]->(p2:Personne {id: $p2})
        WHERE anc.statut = 'actif'
        WITH anc, min(length(path1)) AS dist1, min(length(path2)) AS dist2
        RETURN anc.id AS id, anc.nom AS nom, anc.prenom AS prenom,
               anc.annee_naissance AS annee_naissance,
               dist1, dist2, (dist1 + dist2) AS distance_totale
        ORDER BY distance_totale ASC, anc.annee_naissance DESC
        LIMIT 5
        CYPHER;

        $rows = $this->neo4j->run($query, ['p1' => $p1, 'p2' => $p2]);

        return response()->json([
            'p1' => $p1,
            'p2' => $p2,
            'ancetres_communs' => $rows,
        ]);
    }

    public function lienParente(Request $request): JsonResponse
    {
        $p1 = $request->query('p1');
        $p2 = $request->query('p2');
        if (empty($p1) || empty($p2)) {
            return response()->json(['error' => "Les paramètres 'p1' et 'p2' sont obligatoires"], 400);
        }

        $query = <<<'CYPHER'
        MATCH path = shortestPath((p1:Personne {id: $p1})-[:PARENT_DE|MARIE_A*..12]-(p2:Personne {id: $p2}))
        RETURN [n IN nodes(path) | {id: n.id, nom: n.nom, prenom: n.prenom}] AS noeuds,
               [r IN relationships(path) | type(r)] AS relations,
               length(path) AS distance
        CYPHER;

        $rec = $this->neo4j->single($query, ['p1' => $p1, 'p2' => $p2]);
        if ($rec === null) {
            return response()->json([
                'p1' => $p1,
                'p2' => $p2,
                'trouve' => false,
                'distance' => null,
                'noeuds' => [],
                'relations' => [],
            ]);
        }

        return response()->json([
            'p1' => $p1,
            'p2' => $p2,
            'trouve' => true,
            'distance' => $rec['distance'],
            'noeuds' => $rec['noeuds'],
            'relations' => $rec['relations'],
        ]);
    }
}
