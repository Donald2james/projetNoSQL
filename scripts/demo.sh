#!/usr/bin/env bash
# =============================================================================
# scripts/demo.sh – Démonstration complète du projet P19 (Exigence E10)
# Usage : bash scripts/demo.sh
# =============================================================================
set -euo pipefail

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║   P19 – Généalogie : familles et patrimoine oral            ║"
echo "║   Démonstration complète (IFT533 – 2026-2027)               ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

BASE="http://localhost:8000"

# Fonction d'affichage
demo() { echo -e "\n\033[1;36m>>> $1\033[0m"; }
ok()   { echo -e "\033[1;32m✔ $1\033[0m"; }

# 1. Vérification de la santé globale
demo "1. Vérification de la santé (Django + MongoDB rs0 + Neo4j)"
curl -s "$BASE/api/health/" | python -m json.tool
ok "Django, MongoDB (rs0) et Neo4j sont opérationnels."

# 2. Q6 – Recherche multicritère de personnes
demo "2. Q6 – Recherche multicritère : personnes nommées 'Ndi' (top 3)"
curl -s "$BASE/api/personnes/?nom=Ndi&limit=3" | python -m json.tool | head -40
ok "Recherche par nom dans 50 000 personnes via index MongoDB."

# 3. Q1 – Ascendants (4 générations)
demo "3. Q1 – Ascendants de P000090 sur 4 générations"
curl -s "$BASE/api/genealogie/P000090/ascendants/?generations=4" | python -m json.tool | head -30
ok "Traversée du graphe Neo4j vers les ancêtres."

# 4. Q2 – Descendants
demo "4. Q2 – Descendants de P000001 (jusqu'à 6 générations)"
curl -s "$BASE/api/genealogie/P000001/descendants/?generations=6" | python -m json.tool | head -20
ok "Descente récursive dans le graphe Neo4j."

# 5. Q3 – Cousins germains
demo "5. Q3 – Cousins germains (degré 1) de P000090"
curl -s "$BASE/api/genealogie/P000090/cousins/?degre=1" | python -m json.tool
ok "Cousins calculés par traversée symétrique dans Neo4j."

# 6. Q4 – Ancêtre commun
demo "6. Q4 – Ancêtre commun entre P000090 et P000095"
curl -s "$BASE/api/genealogie/ancetre-commun/?p1=P000090&p2=P000095" | python -m json.tool
ok "Ancêtre commun le plus proche identifié."

# 7. Q5 – Patrimoine oral d'une famille
demo "7. Q5 – Récits du patrimoine oral de la famille F0001 (top 2)"
curl -s "$BASE/api/patrimoine/recits/?famille_id=F0001&limit=2" | python -m json.tool | head -40
ok "Récits (contes, chants, témoignages) stockés dans MongoDB."

# 8. Q8 – Lien de parenté
demo "8. Q8 – Chemin de parenté le plus court : P000090 ↔ P000095"
curl -s "$BASE/api/genealogie/lien/?p1=P000090&p2=P000095" | python -m json.tool
ok "Shortest path calculé par Neo4j via PARENT_DE et MARIE_A."

# 9. Analytique E6
demo "9. Traitements analytiques (E6) – 4 analyses sur 50 000 personnes"
curl -s "$BASE/api/analytique/" | python -m json.tool | head -60
ok "Agrégations MongoDB + Neo4j (tailles par génération, profondeur des arbres, récits par région)."

# 10. Synchronisation Outbox
demo "10. Statut de la synchronisation Outbox MongoDB → Neo4j"
curl -s "$BASE/api/synchronisation/status/" | python -m json.tool
ok "File Outbox opérationnelle (Transactional Outbox pattern)."

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║   Démonstration terminée avec succès.                        ║"
echo "╚══════════════════════════════════════════════════════════════╝"
