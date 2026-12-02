<?php

namespace App\Services;

use Carbon\Carbon;
use InvalidArgumentException;
use Throwable;

/**
 * Service Transactional Outbox (collection MongoDB `evenements` -> Neo4j).
 * Permet d'enregistrer les mutations métier et de les répercuter de façon idempotente dans Neo4j.
 */
class OutboxService
{
    public function __construct(
        private readonly MongoService $mongo,
        private readonly Neo4jService $neo4j,
    ) {}

    public static function nowIso(): string
    {
        return Carbon::now('UTC')->toIso8601String();
    }

    public function enregistrerEvenement(string $typeEvenement, array $donnees): array
    {
        $db = $this->mongo->getDb();
        $evt = [
            '_id' => 'EVT-' . substr(bin2hex(random_bytes(6)), 0, 12),
            'type_evenement' => $typeEvenement,
            'donnees' => $donnees,
            'statut' => 'en_attente',
            'tentatives' => 0,
            'erreur' => null,
            'date_creation' => self::nowIso(),
            'date_traitement' => null,
        ];

        $db->selectCollection('evenements')->insertOne($evt);

        return $evt;
    }

    public function appliquerEvenementNeo4j(array $evt): void
    {
        $etype = $evt['type_evenement'];
        $d = $evt['donnees'];

        if (in_array($etype, ['PERSONNE_CREEE', 'PERSONNE_MODIFIEE'], true)) {
            $this->neo4j->run(
                <<<'CYPHER'
                MERGE (p:Personne {id: $id})
                SET p.nom = $nom,
                    p.prenom = $prenom,
                    p.sexe = $sexe,
                    p.annee_naissance = $annee_naissance,
                    p.version = $version,
                    p.statut = $statut
                WITH p
                OPTIONAL MATCH (f:Famille {id: $famille_id})
                FOREACH (_ IN CASE WHEN f IS NOT NULL THEN [1] ELSE [] END |
                    MERGE (p)-[:APPARTIENT_A]->(f)
                )
                CYPHER,
                [
                    'id' => $d['_id'],
                    'nom' => $d['nom'],
                    'prenom' => $d['prenom'],
                    'sexe' => $d['sexe'] ?? 'M',
                    'annee_naissance' => $d['annee_naissance'] ?? null,
                    'version' => $d['version'] ?? 1,
                    'statut' => $d['statut'] ?? 'actif',
                    'famille_id' => $d['famille_id'] ?? null,
                ]
            );
        } elseif ($etype === 'FAMILLE_CREEE') {
            $this->neo4j->run(
                <<<'CYPHER'
                MERGE (f:Famille {id: $id})
                SET f.nom = $nom, f.region = $region
                CYPHER,
                [
                    'id' => $d['_id'],
                    'nom' => $d['nom'],
                    'region' => $d['region'] ?? null,
                ]
            );
        } elseif ($etype === 'RELATION_PARENT_CREEE') {
            $this->neo4j->run(
                <<<'CYPHER'
                MATCH (par:Personne {id: $parent_id}), (enf:Personne {id: $enfant_id})
                MERGE (par)-[:PARENT_DE]->(enf)
                CYPHER,
                [
                    'parent_id' => $d['parent_id'],
                    'enfant_id' => $d['enfant_id'],
                ]
            );
        } elseif ($etype === 'RELATION_MARIAGE_CREEE') {
            $this->neo4j->run(
                <<<'CYPHER'
                MATCH (a:Personne {id: $p1}), (b:Personne {id: $p2})
                MERGE (a)-[:MARIE_A {date_union: $date_union}]->(b)
                CYPHER,
                [
                    'p1' => $d['personne_1_id'],
                    'p2' => $d['personne_2_id'],
                    'date_union' => $d['date_union'] ?? '',
                ]
            );
        } elseif ($etype === 'DOUBLON_FUSIONNE') {
            $srcId = $d['source_id'];
            $dstId = $d['cible_id'];

            // Transfère les parents de source vers cible
            $this->neo4j->run(
                <<<'CYPHER'
                MATCH (par:Personne)-[r:PARENT_DE]->(src:Personne {id: $src})
                MATCH (dst:Personne {id: $dst})
                WHERE par.id <> dst.id
                MERGE (par)-[:PARENT_DE]->(dst)
                DELETE r
                CYPHER,
                ['src' => $srcId, 'dst' => $dstId]
            );

            // Transfère les enfants de source vers cible
            $this->neo4j->run(
                <<<'CYPHER'
                MATCH (src:Personne {id: $src})-[r:PARENT_DE]->(enf:Personne)
                MATCH (dst:Personne {id: $dst})
                WHERE enf.id <> dst.id
                MERGE (dst)-[:PARENT_DE]->(enf)
                DELETE r
                CYPHER,
                ['src' => $srcId, 'dst' => $dstId]
            );

            // Transfère les mariages et marque source comme fusionnée
            $this->neo4j->run(
                <<<'CYPHER'
                MATCH (src:Personne {id: $src})
                OPTIONAL MATCH (src)-[r:MARIE_A]-(conj:Personne)
                WITH src, collect({rel: r, conj: conj}) AS unions
                MATCH (dst:Personne {id: $dst})
                FOREACH (u IN [x IN unions WHERE x.conj IS NOT NULL AND x.conj.id <> $dst] |
                    MERGE (dst)-[:MARIE_A]->(u.conj)
                    DELETE u.rel
                )
                SET src.statut = 'fusionne', src.fusionnee_dans = $dst
                CYPHER,
                ['src' => $srcId, 'dst' => $dstId]
            );
        } else {
            throw new InvalidArgumentException("Type d'événement inconnu : {$etype}");
        }
    }

    public function traiterEvenement(array $evt): bool
    {
        $evenements = $this->mongo->getDb()->selectCollection('evenements');

        try {
            $this->appliquerEvenementNeo4j($evt);
            $evenements->updateOne(
                ['_id' => $evt['_id']],
                [
                    '$set' => [
                        'statut' => 'traite',
                        'erreur' => null,
                        'date_traitement' => self::nowIso(),
                    ],
                    '$inc' => ['tentatives' => 1],
                ]
            );

            return true;
        } catch (Throwable $exc) {
            $evenements->updateOne(
                ['_id' => $evt['_id']],
                [
                    '$set' => [
                        'statut' => 'erreur',
                        'erreur' => $exc->getMessage(),
                    ],
                    '$inc' => ['tentatives' => 1],
                ]
            );

            return false;
        }
    }
}
