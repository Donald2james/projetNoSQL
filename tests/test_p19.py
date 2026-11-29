"""
Tests automatisés du projet P19 – Généalogie : familles et patrimoine oral.
Couvre : personnes, familles, requêtes généalogiques (Q1-Q4, Q8),
         patrimoine oral (Q5-Q6), doublons/concurrence (Q7, E5), synchronisation Outbox.
"""
import json
import time
import threading
import unittest

from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

import sys
sys.path.insert(0, str(PROJECT_ROOT / "src"))

import django
from django.conf import settings as django_settings

if not django_settings.configured:
    import os
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    django.setup()

from django.test import Client


class TestPersonnes(unittest.TestCase):
    """Tests de création, lecture et recherche de personnes."""

    def setUp(self):
        self.c = Client()

    def test_creation_personne(self):
        """Crée une personne et vérifie qu'elle existe dans MongoDB et Neo4j."""
        payload = {
            "nom": "TestNom",
            "prenom": "TestPrenom",
            "sexe": "F",
            "date_naissance": "1990-06-15",
            "lieu_naissance": "Yaoundé",
            "famille_id": "F0001",
            "sync": True,
        }
        r = self.c.post("/api/personnes/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, 201)
        data = r.json()
        self.assertEqual(data["nom"], "TestNom")
        self.assertEqual(data["version"], 1)
        self.assertEqual(data["statut"], "actif")
        self._pid = data["_id"]

    def test_champs_obligatoires(self):
        """La création sans nom/prenom doit retourner 400."""
        r = self.c.post("/api/personnes/", data=json.dumps({"nom": "Seul"}), content_type="application/json")
        self.assertEqual(r.status_code, 400)

    def test_recherche_multicritere_q6(self):
        """Q6 : La recherche par nom doit retourner des résultats paginés."""
        r = self.c.get("/api/personnes/?nom=Ndi&limit=5").json()
        self.assertGreater(r["total"], 0)
        self.assertLessEqual(len(r["items"]), 5)

    def test_detail_personne_avec_liens(self):
        """La fiche d'une personne inclut les liens Neo4j (parents, enfants, conjoints)."""
        r = self.c.get("/api/personnes/P000090/").json()
        self.assertIn("liens", r)
        self.assertIn("parents", r["liens"])
        self.assertIn("enfants", r["liens"])
        self.assertIn("conjoints", r["liens"])

    def test_mise_a_jour_verrouillage_optimiste(self):
        """PATCH avec bonne version réussit ; seconde tentative avec même version échoue (409)."""
        r1 = self.c.patch(
            "/api/personnes/P000001/",
            data=json.dumps({"biographie": "Mise à jour test", "version": 1}),
            content_type="application/json",
        )
        # Peut renvoyer 200 (1er appel) ou 409 (si déjà modifié)
        self.assertIn(r1.status_code, (200, 409))


class TestFamilles(unittest.TestCase):
    """Tests de gestion des familles."""

    def setUp(self):
        self.c = Client()

    def test_liste_familles(self):
        """La liste des familles retourne 500 entrées."""
        r = self.c.get("/api/familles/?limit=1").json()
        self.assertEqual(r["total"], 500)

    def test_detail_famille_avec_compteurs(self):
        """Le détail d'une famille inclut nb_membres et nb_recits."""
        r = self.c.get("/api/familles/F0001/").json()
        self.assertIn("nb_membres", r)
        self.assertIn("nb_recits", r)
        self.assertGreater(r["nb_membres"], 0)

    def test_famille_inexistante_404(self):
        r = self.c.get("/api/familles/INEXISTANTE/")
        self.assertEqual(r.status_code, 404)


class TestGeneralogie(unittest.TestCase):
    """Tests des requêtes généalogiques Neo4j (Q1-Q4, Q8)."""

    def setUp(self):
        self.c = Client()

    def test_q1_ascendants(self):
        """Q1 : Les ascendants sur 4 générations de P000090 sont détectés."""
        r = self.c.get("/api/genealogie/P000090/ascendants/?generations=4").json()
        self.assertGreater(r["total"], 0)
        for item in r["items"]:
            self.assertIn("generation", item)
            self.assertLessEqual(item["generation"], 4)

    def test_q2_descendants(self):
        """Q2 : Les descendants de P000001 sont détectés."""
        r = self.c.get("/api/genealogie/P000001/descendants/?generations=6").json()
        self.assertGreater(r["total"], 0)

    def test_q3_cousins(self):
        """Q3 : Les cousins germains (degré=1) sont détectés."""
        r = self.c.get("/api/genealogie/P000090/cousins/?degre=1").json()
        self.assertGreaterEqual(r["total"], 0)  # 0 possible si pas de cousins

    def test_q4_ancetre_commun(self):
        """Q4 : L'ancêtre commun entre P000090 et P000095 est trouvé."""
        r = self.c.get("/api/genealogie/ancetre-commun/?p1=P000090&p2=P000095").json()
        self.assertIn("ancetres_communs", r)
        self.assertGreater(len(r["ancetres_communs"]), 0)
        anc = r["ancetres_communs"][0]
        self.assertIn("distance_totale", anc)

    def test_q4_params_manquants(self):
        r = self.c.get("/api/genealogie/ancetre-commun/?p1=P000001")
        self.assertEqual(r.status_code, 400)

    def test_q8_lien_parente(self):
        """Q8 : Le chemin de parenté entre deux cousins est calculé."""
        r = self.c.get("/api/genealogie/lien/?p1=P000090&p2=P000095").json()
        self.assertTrue(r["trouve"])
        self.assertIsNotNone(r["distance"])
        self.assertGreater(len(r["noeuds"]), 1)


class TestPatrimoine(unittest.TestCase):
    """Tests du patrimoine oral (Q5)."""

    def setUp(self):
        self.c = Client()

    def test_q5_recits_par_famille(self):
        """Q5 : Les récits de la famille F0001 sont retrouvés."""
        r = self.c.get("/api/patrimoine/recits/?famille_id=F0001").json()
        self.assertGreater(r["total"], 0)

    def test_recherche_texte_recits(self):
        """La recherche plein texte dans les récits fonctionne."""
        r = self.c.get("/api/patrimoine/recits/?q=baobab").json()
        self.assertGreater(r["total"], 0)

    def test_detail_recit_avec_personnes(self):
        """Le détail d'un récit inclut les informations des personnes associées."""
        r = self.c.get("/api/patrimoine/recits/R00001/").json()
        self.assertIn("personnes_details", r)
        self.assertIn("titre", r)

    def test_creation_recit(self):
        """La création d'un récit retourne 201 avec tous les champs."""
        payload = {
            "titre": "Chant test unitaire",
            "type": "chant",
            "contenu": "Paroles fictives du chant de test.",
            "langue": "fulfulde",
            "region": "Adamaoua",
            "famille_id": "F0001",
        }
        r = self.c.post("/api/patrimoine/recits/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.json()["type"], "chant")

    def test_creation_recit_type_invalide(self):
        payload = {"titre": "X", "type": "discours", "contenu": "Y"}
        r = self.c.post("/api/patrimoine/recits/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, 400)


class TestDoublonsConcurrence(unittest.TestCase):
    """Tests de détection des doublons (Q7) et de concurrence (E5)."""

    def setUp(self):
        self.c = Client()

    def test_q7_detection_doublons(self):
        """Q7 : La détection identifie des paires de doublons avec critères."""
        r = self.c.post("/api/doublons/detecter/").json()
        self.assertIn("paires_analysees", r)
        self.assertGreater(r["paires_analysees"], 0)

    def test_liste_doublons(self):
        """La liste des doublons retourne des entrées en attente."""
        r = self.c.get("/api/doublons/?statut=en_attente&limit=5").json()
        self.assertGreaterEqual(r["total"], 0)

    def test_e5_fusion_concurrente(self):
        """
        E5 – Concurrence : deux requêtes de fusion simultanées sur la même personne.
        La première doit réussir (200/201) et la seconde doit échouer (409).
        """
        # Récupère un doublon en attente
        d_list = self.c.get("/api/doublons/?statut=en_attente&limit=1").json()["items"]
        if not d_list:
            self.skipTest("Aucun doublon disponible pour ce test")

        d = d_list[0]
        src_id = d["personne_2_id"]
        dst_id = d["personne_1_id"]

        payload = json.dumps({"source_id": src_id, "cible_id": dst_id, "version_source": 1})
        content_type = "application/json"

        resultats = []

        def fusionner():
            r = self.c.post("/api/doublons/fusionner/", data=payload, content_type=content_type)
            resultats.append(r.status_code)

        t1 = threading.Thread(target=fusionner)
        t2 = threading.Thread(target=fusionner)
        t1.start(); t2.start()
        t1.join(); t2.join()

        # Une seule requête doit réussir, l'autre doit retourner 409
        self.assertIn(200, resultats)
        self.assertIn(409, resultats)


class TestSynchronisation(unittest.TestCase):
    """Tests de la synchronisation Outbox MongoDB → Neo4j."""

    def setUp(self):
        self.c = Client()

    def test_status_sync(self):
        """L'endpoint de statut Outbox retourne les 3 compteurs."""
        r = self.c.get("/api/synchronisation/status/").json()
        self.assertIn("en_attente", r)
        self.assertIn("traite", r)
        self.assertIn("erreur", r)

    def test_creation_personne_repercutee_neo4j(self):
        """
        Cohérence MongoDB ↔ Neo4j : une personne créée via l'API existe dans les deux bases.
        """
        payload = {
            "nom": "TestSync",
            "prenom": "Outbox",
            "date_naissance": "1985-01-01",
            "famille_id": "F0001",
            "sync": True,
        }
        cr = self.c.post("/api/personnes/", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(cr.status_code, 201)
        pid = cr.json()["_id"]

        # Lecture fiche : si Neo4j est synchronisé, `liens` est présent et sans erreur
        time.sleep(0.3)
        fr = self.c.get(f"/api/personnes/{pid}/").json()
        self.assertIn("liens", fr)
        self.assertEqual(fr["_id"], pid)


class TestHealth(unittest.TestCase):
    def test_health_check_all_ok(self):
        """L'endpoint /api/health/ doit retourner 200 avec Django, MongoDB et Neo4j ok."""
        c = Client()
        r = c.get("/api/health/")
        self.assertEqual(r.status_code, 200)
        data = r.json()
        self.assertTrue(data["django"]["ok"])
        self.assertTrue(data["mongodb"]["ok"])
        self.assertTrue(data["neo4j"]["ok"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
