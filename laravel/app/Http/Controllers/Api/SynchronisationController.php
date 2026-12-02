<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use App\Services\OutboxService;
use Illuminate\Http\JsonResponse;

class SynchronisationController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly OutboxService $outbox,
    ) {}

    public function status(): JsonResponse
    {
        $evenements = $this->mongo->getDb()->selectCollection('evenements');

        return response()->json([
            'en_attente' => $evenements->countDocuments(['statut' => 'en_attente']),
            'traite' => $evenements->countDocuments(['statut' => 'traite']),
            'erreur' => $evenements->countDocuments(['statut' => 'erreur']),
        ]);
    }

    public function run(): JsonResponse
    {
        $evenements = $this->mongo->getDb()->selectCollection('evenements');
        $events = iterator_to_array(
            $evenements->find(
                ['statut' => ['$in' => ['en_attente', 'erreur']]],
                ['sort' => ['date_creation' => 1], 'limit' => 500]
            ),
            false
        );

        $traites = 0;
        $erreurs = 0;
        foreach ($events as $evt) {
            if ($this->outbox->traiterEvenement($evt)) {
                $traites++;
            } else {
                $erreurs++;
            }
        }

        return response()->json([
            'total_lus' => count($events),
            'traites' => $traites,
            'erreurs' => $erreurs,
        ]);
    }
}
