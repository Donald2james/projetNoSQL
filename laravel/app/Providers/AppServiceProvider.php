<?php

namespace App\Providers;

use App\Services\MongoService;
use App\Services\Neo4jService;
use App\Services\OutboxService;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    public function register(): void
    {
        $this->app->singleton(MongoService::class, fn () => new MongoService());
        $this->app->singleton(Neo4jService::class, fn () => new Neo4jService());
        $this->app->singleton(OutboxService::class, fn ($app) => new OutboxService(
            $app->make(MongoService::class),
            $app->make(Neo4jService::class),
        ));
    }

    public function boot(): void
    {
        //
    }
}
