<?php

namespace App\Http\Controllers\Api;

use App\Services\MongoService;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

class DbExplorerController extends BaseApiController
{
    public function __construct(
        private readonly MongoService $mongo,
    ) {}

    public function collections(): JsonResponse
    {
        $db = $this->mongo->getDb();
        $collections = [];

        foreach ($db->listCollections() as $colInfo) {
            $name = $colInfo->getName();
            $col = $db->selectCollection($name);
            $indexes = [];
            foreach ($col->listIndexes() as $idx) {
                $indexes[] = [
                    'name' => $idx->getName(),
                    'key' => $idx->getKey(),
                ];
            }

            $collections[] = [
                'name' => $name,
                'count' => $col->countDocuments(),
                'indexes' => $indexes,
            ];
        }

        usort($collections, static fn (array $a, array $b): int => strcmp($a['name'], $b['name']));

        return response()->json([
            'database' => $db->getDatabaseName(),
            'collections' => $collections,
        ]);
    }

    public function documents(Request $request, string $collection): JsonResponse
    {
        $db = $this->mongo->getDb();
        $allowed = [];
        foreach ($db->listCollections() as $colInfo) {
            $allowed[] = $colInfo->getName();
        }

        if (! in_array($collection, $allowed, true)) {
            return response()->json(['error' => "Collection '{$collection}' introuvable"], 404);
        }

        $filter = [];
        $rawFilter = trim((string) $request->query('filter', ''));
        if ($rawFilter !== '') {
            $decoded = json_decode($rawFilter, true);
            if (json_last_error() !== JSON_ERROR_NONE || ! is_array($decoded)) {
                return response()->json(['error' => 'Filtre JSON invalide'], 400);
            }
            $filter = $decoded;
        }

        [$limit, $skip] = $this->paginationParams($request, 20, 100);
        $col = $db->selectCollection($collection);
        $total = $col->countDocuments($filter);
        $items = iterator_to_array(
            $col->find($filter, ['skip' => $skip, 'limit' => $limit]),
            false
        );

        return response()->json([
            'collection' => $collection,
            'total' => $total,
            'limit' => $limit,
            'skip' => $skip,
            'items' => $items,
        ]);
    }
}
