<?php

return [
    'mongodb' => [
        'uri' => env('MONGO_URI'),
        'database' => env('MONGO_DB_NAME', 'genealogie_db'),
    ],
    'neo4j' => [
        'uri' => env('NEO4J_URI', 'bolt://neo4j:7687'),
        'user' => env('NEO4J_USER', 'neo4j'),
        'password' => env('NEO4J_PASSWORD'),
    ],
];
