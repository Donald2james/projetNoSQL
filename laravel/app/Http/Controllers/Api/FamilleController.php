<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\OutboxService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use MongoDB\BSON\Regex;

class FamilleController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly OutboxService $outbox,
    ) {}

    public function index(Request $request): JsonResponse
    {
        $familles = $this->mongo->getDb()->selectCollection('familles');
        $filtre = [];

        if ($region = $request->query('region')) {
            $filtre['region'] = $region;
        }
        if ($nom = $request->query('nom')) {
            $filtre['nom'] = new Regex(MongoService::escapeRegex((string) $nom), 'i');
        }

        [$limit, $skip] = $this->paginationParams($request);
        $total = $familles->countDocuments($filtre);
        $docs = iterator_to_array(
            $familles->find($filtre, ['skip' => $skip, 'limit' => $limit]),
            false
        );

        return response()->json([
            'total' => $total,
            'limit' => $limit,
            'skip' => $skip,
            'items' => $docs,
        ]);
    }

    public function store(Request $request): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $nom = trim((string) ($payload['nom'] ?? ''));
        if ($nom === '') {
            return response()->json(['error' => "Le champ 'nom' est obligatoire"], 400);
        }

        $famille = [
            '_id' => $payload['_id'] ?? ('F-' . substr(bin2hex(random_bytes(4)), 0, 8)),
            'nom' => $nom,
            'origine' => $payload['origine'] ?? '',
            'region' => $payload['region'] ?? '',
            'description' => $payload['description'] ?? '',
        ];

        $this->mongo->getDb()->selectCollection('familles')->insertOne($famille);

        $evt = $this->outbox->enregistrerEvenement('FAMILLE_CREEE', $famille);
        $this->outbox->traiterEvenement($evt);

        return response()->json($famille, 201);
    }

    public function show(string $familleId): JsonResponse
    {
        $db = $this->mongo->getDb();
        $famille = $db->selectCollection('familles')->findOne(['_id' => $familleId]);
        if ($famille === null) {
            return response()->json(['error' => 'Famille introuvable'], 404);
        }

        $famille['nb_membres'] = $db->selectCollection('personnes')->countDocuments([
            'famille_id' => $familleId,
            'statut' => 'actif',
        ]);
        $famille['nb_recits'] = $db->selectCollection('recits')->countDocuments([
            'famille_id' => $familleId,
        ]);

        return response()->json($famille);
    }
}
