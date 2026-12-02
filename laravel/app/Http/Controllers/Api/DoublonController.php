<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\Neo4jService;
use App\Services\OutboxService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use MongoDB\Operation\FindOneAndUpdate;

class DoublonController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly Neo4jService $neo4j,
        private readonly OutboxService $outbox,
    ) {}

    public function index(Request $request): JsonResponse
    {
        $doublons = $this->mongo->getDb()->selectCollection('doublons');
        $filtre = [];
        if ($statut = $request->query('statut')) {
            $filtre['statut'] = $statut;
        }

        [$limit, $skip] = $this->paginationParams($request);
        $total = $doublons->countDocuments($filtre);
        $items = iterator_to_array(
            $doublons->find($filtre, [
                'sort' => ['score_similarite' => -1],
                'skip' => $skip,
                'limit' => $limit,
            ]),
            false
        );

        return response()->json([
            'total' => $total,
            'limit' => $limit,
            'skip' => $skip,
            'items' => $items,
        ]);
    }

    public function detecter(): JsonResponse
    {
        $db = $this->mongo->getDb();
        $pipeline = [
            ['$match' => ['statut' => 'actif']],
            [
                '$group' => [
                    '_id' => ['nom' => '$nom', 'prenom' => '$prenom', 'famille_id' => '$famille_id'],
                    'personnes' => [
                        '$push' => [
                            'id' => '$_id',
                            'annee_naissance' => '$annee_naissance',
                        ],
                    ],
                    'count' => ['$sum' => 1],
                ],
            ],
            ['$match' => ['count' => ['$gte' => 2]]],
        ];

        $groupes = iterator_to_array($db->selectCollection('personnes')->aggregate($pipeline), false);
        $pairesCandidates = [];

        foreach ($groupes as $g) {
            $pers = $g['personnes'] ?? [];
            $n = count($pers);
            for ($i = 0; $i < $n; $i++) {
                for ($j = $i + 1; $j < $n; $j++) {
                    $p1 = $pers[$i];
                    $p2 = $pers[$j];
                    $a1 = $p1['annee_naissance'] ?? null;
                    $a2 = $p2['annee_naissance'] ?? null;
                    if ($a1 !== null && $a2 !== null && abs($a1 - $a2) <= 2) {
                        $ids = [$p1['id'], $p2['id']];
                        sort($ids);
                        $pairesCandidates[] = ['p1' => $ids[0], 'p2' => $ids[1]];
                    }
                }
            }
        }

        $nouveauxOuMaj = 0;
        if (! empty($pairesCandidates)) {
            $res = $this->neo4j->run(
                <<<'CYPHER'
                UNWIND $rows AS row
                MATCH (a:Personne {id: row.p1}), (b:Personne {id: row.p2})
                OPTIONAL MATCH (par:Personne)-[:PARENT_DE]->(a), (par)-[:PARENT_DE]->(b)
                RETURN row.p1 AS p1, row.p2 AS p2, count(DISTINCT par) AS parents_communs
                CYPHER,
                ['rows' => $pairesCandidates]
            );

            $now = OutboxService::nowIso();
            $doublonsCol = $db->selectCollection('doublons');
            foreach ($res as $r) {
                $parentsCommuns = (int) ($r['parents_communs'] ?? 0);
                $criteres = ['meme_nom_prenom', 'date_proche'];
                $score = 0.70;
                if ($parentsCommuns > 0) {
                    $criteres[] = 'parents_communs';
                    $score = 0.95;
                }

                $doublonsCol->updateOne(
                    ['personne_1_id' => $r['p1'], 'personne_2_id' => $r['p2']],
                    [
                        '$setOnInsert' => [
                            '_id' => 'DBL-' . substr(bin2hex(random_bytes(4)), 0, 8),
                            'statut' => 'en_attente',
                        ],
                        '$set' => [
                            'score_similarite' => $score,
                            'criteres' => $criteres,
                            'date_detection' => $now,
                        ],
                    ],
                    ['upsert' => true]
                );
                $nouveauxOuMaj++;
            }
        }

        return response()->json([
            'paires_analysees' => count($pairesCandidates),
            'doublons_enregistres' => $nouveauxOuMaj,
        ]);
    }

    public function fusionner(Request $request): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $sourceId = $payload['source_id'] ?? null;
        $cibleId = $payload['cible_id'] ?? null;
        $versionSource = $payload['version_source'] ?? null;

        if (empty($sourceId) || empty($cibleId) || $versionSource === null) {
            return response()->json([
                'error' => 'Paramètres obligatoires : source_id, cible_id, version_source',
            ], 400);
        }
        if ($sourceId === $cibleId) {
            return response()->json(['error' => 'source_id et cible_id doivent être différents'], 400);
        }

        $db = $this->mongo->getDb();
        $personnes = $db->selectCollection('personnes');
        $cible = $personnes->findOne(['_id' => $cibleId, 'statut' => 'actif']);
        if ($cible === null) {
            return response()->json(['error' => 'Personne cible introuvable ou inactive'], 404);
        }

        // 1. Verrouillage optimiste atomique sur la personne source (E5)
        $now = OutboxService::nowIso();
        $sourceVerrouillee = $personnes->findOneAndUpdate(
            ['_id' => $sourceId, 'statut' => 'actif', 'version' => (int) $versionSource],
            [
                '$set' => ['statut' => 'fusionne', 'fusionnee_dans' => $cibleId, 'date_maj' => $now],
                '$inc' => ['version' => 1],
            ],
            ['returnDocument' => FindOneAndUpdate::RETURN_DOCUMENT_AFTER]
        );

        if ($sourceVerrouillee === null) {
            $existe = $personnes->findOne(['_id' => $sourceId]);
            if ($existe === null) {
                return response()->json(['error' => 'Personne source introuvable'], 404);
            }

            return response()->json([
                'error' => 'Conflit de concurrence (E5) : cette personne a déjà été fusionnée ou modifiée',
                'statut_actuel' => $existe['statut'] ?? null,
                'version_actuelle' => $existe['version'] ?? null,
            ], 409);
        }

        // 2. Réattribution des récits et documents dans MongoDB (cohérence des références)
        $recits = $db->selectCollection('recits');
        $recits->updateMany(['auteur_id' => $sourceId], ['$set' => ['auteur_id' => $cibleId]]);
        $recits->updateMany(['personnes_associees' => $sourceId], ['$addToSet' => ['personnes_associees' => $cibleId]]);
        $recits->updateMany(['personnes_associees' => $sourceId], ['$pull' => ['personnes_associees' => $sourceId]]);
        $db->selectCollection('documents')->updateMany(['personne_id' => $sourceId], ['$set' => ['personne_id' => $cibleId]]);

        // Mise à jour de la fiche doublon éventuelle
        $ids = [$sourceId, $cibleId];
        sort($ids);
        $db->selectCollection('doublons')->updateMany(
            [
                '$or' => [
                    ['personne_1_id' => $ids[0], 'personne_2_id' => $ids[1]],
                    ['personne_1_id' => $sourceId],
                    ['personne_2_id' => $sourceId],
                ],
            ],
            ['$set' => ['statut' => 'fusionne']]
        );

        // 3. Propagation dans Neo4j via Transactional Outbox
        $evt = $this->outbox->enregistrerEvenement('DOUBLON_FUSIONNE', [
            'source_id' => $sourceId,
            'cible_id' => $cibleId,
        ]);
        $this->outbox->traiterEvenement($evt);

        return response()->json([
            'ok' => true,
            'source_id' => $sourceId,
            'cible_id' => $cibleId,
            'nouvelle_version_source' => $sourceVerrouillee['version'],
        ]);
    }
}
