<?php

namespace App\Services;

use Laudis\Neo4j\Authentication\Authenticate;
use Laudis\Neo4j\ClientBuilder;
use Laudis\Neo4j\Contracts\ClientInterface;
use Laudis\Neo4j\Types\CypherList;
use Laudis\Neo4j\Types\CypherMap;
use RuntimeException;

/**
 * Service de connexion à Neo4j via laudis/neo4j-php-client (protocole Bolt).
 * Gère un client singleton réutilisable par l'ensemble de l'application Laravel.
 */
class Neo4jService
{
    private ?ClientInterface $client = null;

    public function getClient(): ClientInterface
    {
        if ($this->client === null) {
            $uri = config('nosql.neo4j.uri');
            $user = config('nosql.neo4j.user');
            $password = config('nosql.neo4j.password');

            if (empty($uri) || empty($user) || empty($password)) {
                throw new RuntimeException('NEO4J_URI, NEO4J_USER ou NEO4J_PASSWORD manquant dans .env');
            }

            $this->client = ClientBuilder::create()
                ->withDriver('bolt', $uri, Authenticate::basic($user, $password))
                ->withDefaultDriver('bolt')
                ->build();
        }

        return $this->client;
    }

    /**
     * Exécute une requête Cypher et retourne les résultats sous forme de tableaux PHP natifs.
     *
     * @return array<int, array<string, mixed>>
     */
    public function run(string $cypher, array $params = []): array
    {
        $result = $this->getClient()->run($cypher, $params);
        $rows = [];
        foreach ($result as $record) {
            $rows[] = $this->normalizeValue($record);
        }

        return $rows;
    }

    /**
     * Exécute une requête Cypher et retourne la première ligne ou null.
     *
     * @return array<string, mixed>|null
     */
    public function single(string $cypher, array $params = []): ?array
    {
        $rows = $this->run($cypher, $params);

        return $rows[0] ?? null;
    }

    public function ping(): array
    {
        $rec = $this->single('RETURN 1 AS ok');

        return ['ok' => ($rec['ok'] ?? null) === 1];
    }

    private function normalizeValue(mixed $value): mixed
    {
        if ($value instanceof CypherMap) {
            $out = [];
            foreach ($value as $k => $v) {
                $out[$k] = $this->normalizeValue($v);
            }

            return $out;
        }

        if ($value instanceof CypherList) {
            $out = [];
            foreach ($value as $v) {
                $out[] = $this->normalizeValue($v);
            }

            return $out;
        }

        if (is_array($value)) {
            $out = [];
            foreach ($value as $k => $v) {
                $out[$k] = $this->normalizeValue($v);
            }

            return $out;
        }

        return $value;
    }
}
