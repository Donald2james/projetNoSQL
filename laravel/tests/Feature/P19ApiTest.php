<?php

namespace Tests\Feature;

use Tests\TestCase;

class P19ApiTest extends TestCase
{
    public function test_api_index(): void
    {
        $response = $this->getJson('/api');
        $response->assertStatus(200)
            ->assertJsonStructure(['projet', 'version', 'routes']);
    }

    public function test_health_check_all_ok(): void
    {
        $response = $this->getJson('/api/health');
        $response->assertStatus(200)
            ->assertJsonPath('laravel.ok', true)
            ->assertJsonPath('mongodb.ok', true)
            ->assertJsonPath('neo4j.ok', true);
    }

    public function test_liste_familles(): void
    {
        $response = $this->getJson('/api/familles?limit=1');
        $response->assertStatus(200)
            ->assertJsonPath('total', 500);
    }

    public function test_detail_famille_avec_compteurs(): void
    {
        $response = $this->getJson('/api/familles/F0001');
        $response->assertStatus(200)
            ->assertJsonStructure(['_id', 'nom', 'nb_membres', 'nb_recits']);
        $this->assertGreaterThan(0, $response->json('nb_membres'));
    }

    public function test_famille_inexistante_404(): void
    {
        $this->getJson('/api/familles/INEXISTANTE')->assertStatus(404);
    }

    public function test_creation_personne_et_champs_obligatoires(): void
    {
        $this->postJson('/api/personnes', ['nom' => 'Seul'])
            ->assertStatus(400);

        $response = $this->postJson('/api/personnes', [
            'nom' => 'TestLaravelNom',
            'prenom' => 'TestLaravelPrenom',
            'sexe' => 'F',
            'date_naissance' => '1990-06-15',
            'lieu_naissance' => 'Yaoundé',
            'famille_id' => 'F0001',
            'sync' => true,
        ]);

        $response->assertStatus(201)
            ->assertJsonPath('nom', 'TestLaravelNom')
            ->assertJsonPath('version', 1)
            ->assertJsonPath('statut', 'actif');

        $pid = $response->json('_id');
        $detail = $this->getJson("/api/personnes/{$pid}");
        $detail->assertStatus(200)
            ->assertJsonStructure(['_id', 'liens' => ['parents', 'enfants', 'conjoints']]);
    }

    public function test_recherche_multicritere_q6(): void
    {
        $response = $this->getJson('/api/personnes?nom=Ndi&limit=5');
        $response->assertStatus(200);
        $this->assertGreaterThan(0, $response->json('total'));
        $this->assertLessThanOrEqual(5, count($response->json('items')));
    }

    public function test_detail_personne_avec_liens(): void
    {
        $this->getJson('/api/personnes/P000090')
            ->assertStatus(200)
            ->assertJsonStructure(['liens' => ['parents', 'enfants', 'conjoints']]);
    }

    public function test_mise_a_jour_verrouillage_optimiste(): void
    {
        $response = $this->patchJson('/api/personnes/P000001', [
            'biographie' => 'Mise à jour test Laravel',
            'version' => 1,
        ]);
        $this->assertContains($response->status(), [200, 409]);
    }

    public function test_q1_ascendants(): void
    {
        $response = $this->getJson('/api/genealogie/P000090/ascendants?generations=4');
        $response->assertStatus(200);
        $this->assertGreaterThan(0, $response->json('total'));
        foreach ($response->json('items') as $item) {
            $this->assertArrayHasKey('generation', $item);
            $this->assertLessThanOrEqual(4, $item['generation']);
        }
    }

    public function test_q2_descendants(): void
    {
        $response = $this->getJson('/api/genealogie/P000001/descendants?generations=6');
        $response->assertStatus(200);
        $this->assertGreaterThan(0, $response->json('total'));
    }

    public function test_q3_cousins(): void
    {
        $response = $this->getJson('/api/genealogie/P000090/cousins?degre=1');
        $response->assertStatus(200);
        $this->assertGreaterThanOrEqual(0, $response->json('total'));
    }

    public function test_q4_ancetre_commun(): void
    {
        $this->getJson('/api/genealogie/ancetre-commun?p1=P000001')
            ->assertStatus(400);

        $response = $this->getJson('/api/genealogie/ancetre-commun?p1=P000090&p2=P000095');
        $response->assertStatus(200)
            ->assertJsonStructure(['p1', 'p2', 'ancetres_communs']);
        $this->assertGreaterThan(0, count($response->json('ancetres_communs')));
        $this->assertArrayHasKey('distance_totale', $response->json('ancetres_communs.0'));
    }

    public function test_q8_lien_parente(): void
    {
        $response = $this->getJson('/api/genealogie/lien?p1=P000090&p2=P000095');
        $response->assertStatus(200)
            ->assertJsonPath('trouve', true);
        $this->assertNotNull($response->json('distance'));
        $this->assertGreaterThan(1, count($response->json('noeuds')));
    }

    public function test_q5_patrimoine_recits(): void
    {
        $r1 = $this->getJson('/api/patrimoine/recits?famille_id=F0001');
        $r1->assertStatus(200);
        $this->assertGreaterThan(0, $r1->json('total'));

        $r2 = $this->getJson('/api/patrimoine/recits?q=baobab');
        $r2->assertStatus(200);
        $this->assertGreaterThan(0, $r2->json('total'));

        $this->getJson('/api/patrimoine/recits/R00001')
            ->assertStatus(200)
            ->assertJsonStructure(['titre', 'personnes_details']);

        $this->postJson('/api/patrimoine/recits', [
            'titre' => 'X',
            'type' => 'discours',
            'contenu' => 'Y',
        ])->assertStatus(400);

        $this->postJson('/api/patrimoine/recits', [
            'titre' => 'Chant test unitaire Laravel',
            'type' => 'chant',
            'contenu' => 'Paroles fictives du chant de test.',
            'langue' => 'fulfulde',
            'region' => 'Adamaoua',
            'famille_id' => 'F0001',
        ])->assertStatus(201)->assertJsonPath('type', 'chant');
    }

    public function test_q7_doublons_et_e5_fusion_conflit(): void
    {
        $det = $this->postJson('/api/doublons/detecter');
        $det->assertStatus(200)
            ->assertJsonStructure(['paires_analysees', 'doublons_enregistres']);
        $this->assertGreaterThan(0, $det->json('paires_analysees'));

        $list = $this->getJson('/api/doublons?statut=en_attente&limit=1');
        $list->assertStatus(200);
        $items = $list->json('items');
        if (empty($items)) {
            $this->markTestSkipped('Aucun doublon en attente disponible pour tester E5.');
        }

        $d = $items[0];
        $payload = [
            'source_id' => $d['personne_2_id'],
            'cible_id' => $d['personne_1_id'],
            'version_source' => 1,
        ];

        $first = $this->postJson('/api/doublons/fusionner', $payload);
        $first->assertStatus(200)->assertJsonPath('ok', true);

        // Second appel avec la même version -> doit retourner 409 (E5)
        $second = $this->postJson('/api/doublons/fusionner', $payload);
        $second->assertStatus(409);
    }

    public function test_synchronisation_status_et_analytique_e6(): void
    {
        $this->getJson('/api/synchronisation/status')
            ->assertStatus(200)
            ->assertJsonStructure(['en_attente', 'traite', 'erreur']);

        $this->getJson('/api/analytique')
            ->assertStatus(200)
            ->assertJsonStructure([
                'A1_taille_moyenne_par_generation',
                'A2_profondeur_arbres_neo4j',
                'A3_recits_par_region',
                'A4_recits_par_type_et_langue',
            ]);

        $this->getJson('/api/explorer/collections')
            ->assertStatus(200)
            ->assertJsonStructure(['database', 'collections']);

        $this->getJson('/api/explorer/collections/familles?limit=2')
            ->assertStatus(200)
            ->assertJsonPath('collection', 'familles');
    }
}
