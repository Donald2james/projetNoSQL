<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\OutboxService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class PatrimoineController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
    ) {}

    public function recitsIndex(Request $request): JsonResponse
    {
        $recits = $this->mongo->getDb()->selectCollection('recits');
        $filtre = [];

        if ($familleId = $request->query('famille_id')) {
            $filtre['famille_id'] = $familleId;
        }
        if ($personneId = $request->query('personne_id')) {
            $filtre['$or'] = [
                ['auteur_id' => $personneId],
                ['personnes_associees' => $personneId],
            ];
        }
        if ($typeR = $request->query('type')) {
            $filtre['type'] = $typeR;
        }
        if ($region = $request->query('region')) {
            $filtre['region'] = $region;
        }
        if ($q = $request->query('q')) {
            $filtre['$text'] = ['$search' => (string) $q];
        }

        [$limit, $skip] = $this->paginationParams($request);
        $total = $recits->countDocuments($filtre);
        $items = iterator_to_array(
            $recits->find($filtre, ['skip' => $skip, 'limit' => $limit]),
            false
        );

        return response()->json([
            'total' => $total,
            'limit' => $limit,
            'skip' => $skip,
            'items' => $items,
        ]);
    }

    public function recitsStore(Request $request): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $titre = trim((string) ($payload['titre'] ?? ''));
        $contenu = trim((string) ($payload['contenu'] ?? ''));
        $typeR = $payload['type'] ?? 'recit';

        if ($titre === '' || $contenu === '') {
            return response()->json(['error' => "Les champs 'titre' et 'contenu' sont obligatoires"], 400);
        }
        if (! in_array($typeR, ['recit', 'conte', 'chant', 'temoignage'], true)) {
            return response()->json(['error' => 'Type invalide (recit, conte, chant, temoignage)'], 400);
        }

        $recit = [
            '_id' => $payload['_id'] ?? ('R-' . substr(bin2hex(random_bytes(4)), 0, 8)),
            'titre' => $titre,
            'type' => $typeR,
            'contenu' => $contenu,
            'langue' => $payload['langue'] ?? 'français',
            'region' => $payload['region'] ?? '',
            'auteur_id' => $payload['auteur_id'] ?? null,
            'personnes_associees' => $payload['personnes_associees'] ?? [],
            'famille_id' => $payload['famille_id'] ?? null,
            'date_creation' => OutboxService::nowIso(),
        ];

        $this->mongo->getDb()->selectCollection('recits')->insertOne($recit);

        return response()->json($recit, 201);
    }

    public function recitDetail(string $recitId): JsonResponse
    {
        $db = $this->mongo->getDb();
        $recit = $db->selectCollection('recits')->findOne(['_id' => $recitId]);
        if ($recit === null) {
            return response()->json(['error' => 'Récit introuvable'], 404);
        }

        $idsPersonnes = is_array($recit['personnes_associees'] ?? null)
            ? array_values($recit['personnes_associees'])
            : [];
        if (! empty($recit['auteur_id'])) {
            $idsPersonnes[] = $recit['auteur_id'];
        }

        $personnes = empty($idsPersonnes)
            ? []
            : iterator_to_array(
                $db->selectCollection('personnes')->find(
                    ['_id' => ['$in' => $idsPersonnes]],
                    ['projection' => ['_id' => 1, 'nom' => 1, 'prenom' => 1]]
                ),
                false
            );

        $recit['personnes_details'] = $personnes;

        return response()->json($recit);
    }

    public function documentsIndex(Request $request): JsonResponse
    {
        $documents = $this->mongo->getDb()->selectCollection('documents');
        $filtre = [];

        if ($personneId = $request->query('personne_id')) {
            $filtre['personne_id'] = $personneId;
        }
        if ($familleId = $request->query('famille_id')) {
            $filtre['famille_id'] = $familleId;
        }

        [$limit, $skip] = $this->paginationParams($request);
        $total = $documents->countDocuments($filtre);
        $items = iterator_to_array(
            $documents->find($filtre, ['skip' => $skip, 'limit' => $limit]),
            false
        );

        return response()->json([
            'total' => $total,
            'limit' => $limit,
            'skip' => $skip,
            'items' => $items,
        ]);
    }

    public function documentsStore(Request $request): JsonResponse
    {
        [$payload, $error] = $this->parseJsonPayload($request);
        if ($error !== null) {
            return $error;
        }

        $nom = trim((string) ($payload['nom'] ?? ''));
        $chemin = trim((string) ($payload['chemin_fichier'] ?? ''));
        if ($nom === '' || $chemin === '') {
            return response()->json(['error' => "Les champs 'nom' et 'chemin_fichier' sont obligatoires"], 400);
        }

        $doc = [
            '_id' => $payload['_id'] ?? ('D-' . substr(bin2hex(random_bytes(4)), 0, 8)),
            'nom' => $nom,
            'type' => $payload['type'] ?? 'acte',
            'chemin_fichier' => $chemin,
            'personne_id' => $payload['personne_id'] ?? null,
            'famille_id' => $payload['famille_id'] ?? null,
            'date_ajout' => OutboxService::nowIso(),
        ];

        $this->mongo->getDb()->selectCollection('documents')->insertOne($doc);

        return response()->json($doc, 201);
    }
}
