<?php

namespace App\Services;

use MongoDB\Client;
use MongoDB\Database;
use RuntimeException;

/**
 * Service de connexion à MongoDB via le driver officiel PHP.
 * Gère un client singleton réutilisable par l'ensemble de l'application Laravel.
 */
class MongoService
{
    private ?Client $client = null;

    public function getClient(): Client
    {
        if ($this->client === null) {
            $uri = config('nosql.mongodb.uri');
            if (empty($uri)) {
                throw new RuntimeException('MONGO_URI est manquant dans le fichier .env');
            }

            $this->client = new Client(
                $uri,
                ['serverSelectionTimeoutMS' => 5000],
                ['typeMap' => ['root' => 'array', 'document' => 'array', 'array' => 'array']]
            );
        }

        return $this->client;
    }

    public function getDb(): Database
    {
        $dbName = config('nosql.mongodb.database', 'genealogie_db');

        return $this->getClient()->selectDatabase($dbName, [
            'typeMap' => ['root' => 'array', 'document' => 'array', 'array' => 'array'],
        ]);
    }

    public function ping(): array
    {
        $client = $this->getClient();
        $admin = $client->selectDatabase('admin', [
            'typeMap' => ['root' => 'array', 'document' => 'array', 'array' => 'array'],
        ]);

        $admin->command(['ping' => 1]);
        $hello = $admin->command(['hello' => 1])->toArray()[0] ?? [];

        return [
            'ok' => true,
            'setName' => $hello['setName'] ?? null,
            'isWritablePrimary' => $hello['isWritablePrimary'] ?? null,
            'hosts' => $hello['hosts'] ?? [],
        ];
    }

    /**
     * Échappe les métacaractères PCRE pour construire une regex sûre depuis une entrée utilisateur.
     */
    public static function escapeRegex(string $value): string
    {
        return preg_quote($value, '/');
    }
}
