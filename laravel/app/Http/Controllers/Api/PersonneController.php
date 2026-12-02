<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\Neo4jService;
use App\Services\OutboxService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use MongoDB\BSON\Regex;
use MongoDB\Operation\FindOneAndUpdate;

class PersonneController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly Neo4jService $neo4j,
        private readonly OutboxService $outbox,
    ) {}

    public function index(Request $request): JsonResponse
    {
        $personnes = $this->mongo->getDb()->selectCollection('personnes');
        $filtre = ['statut' => 'actif'];

        if ($nom = $request->query('nom')) {
            $filtre['nom'] = new Regex('^' . MongoService::escapeRegex((string) $nom), 'i');
        }
        if ($prenom = $request->query('prenom')) {
            $filtre['prenom'] = new Regex('^' . MongoService::escapeRegex((string) $prenom), 'i');
        }
        if ($lieu = $request->query('lieu')) {
            $filtre['lieu_naissance'] = new Regex(MongoService::escapeRegex((string) $lieu), 'i');
        }
        if ($familleId = $request->query('famille_id')) {
            $filtre['famille_id'] = $familleId;
        }

        [$limit, $skip] = $this->paginationParams($request);
        $total = $personnes->countDocuments($filtre);
        $items = iterator_to_array(
            $personnes->find($filtre, ['skip' => $skip, 'limit' => $limit]),
            false
        );

        return response()->json([
            'total' => $total,
            'limit' => $limit,
            'skip' => $skip,
            'items' => $items,
        ]);
    }

    public function store(Request $request): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $nom = trim((string) ($payload['nom'] ?? ''));
        $prenom = trim((string) ($payload['prenom'] ?? ''));
        if ($nom === '' || $prenom === '') {
            return response()->json(['error' => "Les champs 'nom' et 'prenom' sont obligatoires"], 400);
        }

        $dateNaiss = $payload['date_naissance'] ?? null;
        $anneeNaiss = $payload['annee_naissance'] ?? null;
        if ($anneeNaiss === null && is_string($dateNaiss) && strlen($dateNaiss) >= 4 && ctype_digit(substr($dateNaiss, 0, 4))) {
            $anneeNaiss = (int) substr($dateNaiss, 0, 4);
        }

        $now = OutboxService::nowIso();
        $personne = [
            '_id' => $payload['_id'] ?? ('P-' . substr(bin2hex(random_bytes(4)), 0, 8)),
            'nom' => $nom,
            'prenom' => $prenom,
            'sexe' => $payload['sexe'] ?? 'M',
            'date_naissance' => $dateNaiss,
            'annee_naissance' => $anneeNaiss,
            'lieu_naissance' => $payload['lieu_naissance'] ?? null,
            'date_deces' => $payload['date_deces'] ?? null,
            'lieu_deces' => $payload['lieu_deces'] ?? null,
            'biographie' => $payload['biographie'] ?? '',
            'famille_id' => $payload['famille_id'] ?? null,
            'version' => 1,
            'statut' => 'actif',
            'fusionnee_dans' => null,
            'date_creation' => $now,
            'date_maj' => $now,
        ];

        $this->mongo->getDb()->selectCollection('personnes')->insertOne($personne);

        $evt = $this->outbox->enregistrerEvenement('PERSONNE_CREEE', $personne);
        if ($payload['sync'] ?? true) {
            $this->outbox->traiterEvenement($evt);
        }

        return response()->json($personne, 201);
    }

    public function show(string $personneId): JsonResponse
    {
        $personne = $this->mongo->getDb()->selectCollection('personnes')->findOne(['_id' => $personneId]);
        if ($personne === null) {
            return response()->json(['error' => 'Personne introuvable'], 404);
        }

        $rec = $this->neo4j->single(
            <<<'CYPHER'
            MATCH (p:Personne {id: $id})
            OPTIONAL MATCH (par:Personne)-[:PARENT_DE]->(p)
            OPTIONAL MATCH (p)-[:PARENT_DE]->(enf:Personne)
            OPTIONAL MATCH (p)-[:MARIE_A]-(conj:Personne)
            RETURN collect(DISTINCT {id: par.id, nom: par.nom, prenom: par.prenom}) AS parents,
                   collect(DISTINCT {id: enf.id, nom: enf.nom, prenom: enf.prenom}) AS enfants,
                   collect(DISTINCT {id: conj.id, nom: conj.nom, prenom: conj.prenom}) AS conjoints
            CYPHER,
            ['id' => $personneId]
        );

        $filterLinks = static fn (?array $list): array => array_values(
            array_filter($list ?? [], static fn ($x): bool => ($x['id'] ?? null) !== null)
        );

        $personne['liens'] = [
            'parents' => $filterLinks($rec['parents'] ?? []),
            'enfants' => $filterLinks($rec['enfants'] ?? []),
            'conjoints' => $filterLinks($rec['conjoints'] ?? []),
        ];

        return response()->json($personne);
    }

    public function update(Request $request, string $personneId): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $champsAutorises = [
            'nom', 'prenom', 'sexe', 'date_naissance', 'annee_naissance',
            'lieu_naissance', 'date_deces', 'lieu_deces', 'biographie', 'famille_id',
        ];
        $updates = array_intersect_key($payload, array_flip($champsAutorises));
        if (empty($updates)) {
            return response()->json(['error' => 'Aucun champ modifiable fourni'], 400);
        }

        $updates['date_maj'] = OutboxService::nowIso();
        $filtre = ['_id' => $personneId, 'statut' => 'actif'];
        if (array_key_exists('version', $payload)) {
            $filtre['version'] = (int) $payload['version'];
        }

        $personnes = $this->mongo->getDb()->selectCollection('personnes');
        $maj = $personnes->findOneAndUpdate(
            $filtre,
            ['$set' => $updates, '$inc' => ['version' => 1]],
            ['returnDocument' => FindOneAndUpdate::RETURN_DOCUMENT_AFTER]
        );

        if ($maj === null) {
            $existe = $personnes->findOne(['_id' => $personneId]);
            if ($existe === null) {
                return response()->json(['error' => 'Personne introuvable'], 404);
            }

            return response()->json([
                'error' => 'Conflit de version optimiste : la fiche a été modifiée entre-temps',
            ], 409);
        }

        $evt = $this->outbox->enregistrerEvenement('PERSONNE_MODIFIEE', $maj);
        $this->outbox->traiterEvenement($evt);

        return response()->json($maj);
    }

    public function createRelation(Request $request): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $rtype = $payload['type'] ?? null;
        $sourceId = $payload['source_id'] ?? null;
        $cibleId = $payload['cible_id'] ?? null;

        if (! in_array($rtype, ['PARENT_DE', 'MARIE_A'], true) || empty($sourceId) || empty($cibleId)) {
            return response()->json([
                'error' => "Paramètres requis : type ('PARENT_DE'|'MARIE_A'), source_id, cible_id",
            ], 400);
        }
        if ($sourceId === $cibleId) {
            return response()->json(['error' => 'Une personne ne peut pas être liée à elle-même'], 400);
        }

        $count = $this->mongo->getDb()->selectCollection('personnes')->countDocuments([
            '_id' => ['$in' => [$sourceId, $cibleId]],
            'statut' => 'actif',
        ]);
        if ($count < 2) {
            return response()->json(['error' => 'Une des deux personnes est introuvable ou inactive'], 404);
        }

        if ($rtype === 'PARENT_DE') {
            $evt = $this->outbox->enregistrerEvenement('RELATION_PARENT_CREEE', [
                'parent_id' => $sourceId,
                'enfant_id' => $cibleId,
            ]);
        } else {
            $evt = $this->outbox->enregistrerEvenement('RELATION_MARIAGE_CREEE', [
                'personne_1_id' => $sourceId,
                'personne_2_id' => $cibleId,
                'date_union' => $payload['date_union'] ?? '',
            ]);
        }

        if (! $this->outbox->traiterEvenement($evt)) {
            return response()->json(['error' => 'Échec de création de la relation dans Neo4j'], 500);
        }

        return response()->json([
            'ok' => true,
            'type' => $rtype,
            'source_id' => $sourceId,
            'cible_id' => $cibleId,
        ], 201);
    }
}
