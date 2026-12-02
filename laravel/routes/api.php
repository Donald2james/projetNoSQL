<?php

use App\Http\Controllers\Api\AnalytiqueController;
use App\Http\Controllers\Api\DbExplorerController;
use App\Http\Controllers\Api\DoublonController;
use App\Http\Controllers\Api\FamilleController;
use App\Http\Controllers\Api\GenealogieController;
use App\Http\Controllers\Api\PatrimoineController;
use App\Http\Controllers\Api\PersonneController;
use App\Http\Controllers\Api\SynchronisationController;
use App\Http\Controllers\Api\SystemController;
use Illuminate\Support\Facades\Route;

Route::get('/', [SystemController::class, 'index']);
Route::get('/health', [SystemController::class, 'health']);

Route::prefix('familles')->group(function (): void {
    Route::get('/', [FamilleController::class, 'index']);
    Route::post('/', [FamilleController::class, 'store']);
    Route::get('/{familleId}', [FamilleController::class, 'show']);
});

Route::prefix('personnes')->group(function (): void {
    Route::get('/', [PersonneController::class, 'index']);
    Route::post('/', [PersonneController::class, 'store']);
    Route::post('/relations', [PersonneController::class, 'createRelation']);
    Route::get('/{personneId}', [PersonneController::class, 'show']);
    Route::patch('/{personneId}', [PersonneController::class, 'update']);
});

Route::prefix('genealogie')->group(function (): void {
    Route::get('/ancetre-commun', [GenealogieController::class, 'ancetreCommun']);
    Route::get('/lien', [GenealogieController::class, 'lienParente']);
    Route::get('/{personneId}/ascendants', [GenealogieController::class, 'ascendants']);
    Route::get('/{personneId}/descendants', [GenealogieController::class, 'descendants']);
    Route::get('/{personneId}/cousins', [GenealogieController::class, 'cousins']);
});

Route::prefix('patrimoine')->group(function (): void {
    Route::get('/recits', [PatrimoineController::class, 'recitsIndex']);
    Route::post('/recits', [PatrimoineController::class, 'recitsStore']);
    Route::get('/recits/{recitId}', [PatrimoineController::class, 'recitDetail']);
    Route::get('/documents', [PatrimoineController::class, 'documentsIndex']);
    Route::post('/documents', [PatrimoineController::class, 'documentsStore']);
});

Route::prefix('doublons')->group(function (): void {
    Route::get('/', [DoublonController::class, 'index']);
    Route::post('/detecter', [DoublonController::class, 'detecter']);
    Route::post('/fusionner', [DoublonController::class, 'fusionner']);
});

Route::prefix('synchronisation')->group(function (): void {
    Route::get('/status', [SynchronisationController::class, 'status']);
    Route::post('/run', [SynchronisationController::class, 'run']);
});

Route::get('/analytique', [AnalytiqueController::class, 'index']);

Route::prefix('explorer')->group(function (): void {
    Route::get('/collections', [DbExplorerController::class, 'collections']);
    Route::get('/collections/{collection}', [DbExplorerController::class, 'documents']);
});
