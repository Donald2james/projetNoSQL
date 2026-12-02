<?php

return [
    'mongodb' => [
        'uri' => env('MONGO_URI', 'mongodb://genealogie_admin:MongoP19DevPass2026!@mongo1:27017,mongo2:27017,mongo3:27017/?replicaSet=rs0&authSource=admin'),
        'database' => env('MONGO_DB_NAME', 'genealogie_db'),
    ],
    'neo4j' => [
        'uri' => env('NEO4J_URI', 'bolt://neo4j:7687'),
        'user' => env('NEO4J_USER', 'neo4j'),
        'password' => env('NEO4J_PASSWORD', 'Neo4jP19DevPass2026!'),
    ],
];
