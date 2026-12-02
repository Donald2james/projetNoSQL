<?php

namespace App\Http\Controllers\Api;

use App\Http\Controllers\Controller;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

abstract class BaseApiController extends Controller
{
    /**
     * Décode le corps JSON de la requête.
     * Retourne [array $payload, ?JsonResponse $errorResponse].
     *
     * @return array{0: array<string, mixed>, 1: ?JsonResponse}
     */
    protected function parseJsonPayload(Request $request): array
    {
        $raw = trim((string) $request->getContent());
        if ($raw === '') {
            return [[], null];
        }

        $decoded = json_decode($raw, true);
        if (json_last_error() !== JSON_ERROR_NONE || ! is_array($decoded)) {
            return [[], response()->json(['error' => 'JSON invalide'], 400)];
        }

        return [$decoded, null];
    }

    /**
     * Borne un entier entre $min et $max avec valeur par défaut.
     */
    protected function clampInt(mixed $val, int $default, int $min, int $max): int
    {
        if ($val === null || $val === '' || ! is_numeric($val)) {
            return $default;
        }

        return max($min, min((int) $val, $max));
    }

    /**
     * Extrait et borne (limit, skip) pour la pagination.
     *
     * @return array{0: int, 1: int}
     */
    protected function paginationParams(Request $request, int $defaultLimit = 20, int $maxLimit = 100): array
    {
        $limit = min((int) $request->query('limit', $defaultLimit), $maxLimit);
        if ($limit < 1) {
            $limit = $defaultLimit;
        }
        $skip = max((int) $request->query('skip', 0), 0);

        return [$limit, $skip];
    }
}
