"""
Générateur de données fictives reproductible pour le projet P19.
Produit par défaut 50 000 personnes sur 6 générations, 500 familles et 10 000 récits,
ainsi que des liens de parenté (PARENT_DE, MARIE_A, APPARTIENT_A) et des doublons injectés.
"""
import random
from datetime import datetime, timezone

REGIONS = [
    "Adamaoua",
    "Nord",
    "Extrême-Nord",
    "Centre",
    "Littoral",
    "Ouest",
    "Nord-Ouest",
    "Sud-Ouest",
    "Est",
    "Sud",
]

VILLES_PAR_REGION = {
    "Adamaoua": ["Ngaoundéré", "Tibati", "Tignère", "Banyo", "Meiganga"],
    "Nord": ["Garoua", "Guider", "Poli", "Lagdo", "Figuil"],
    "Extrême-Nord": ["Maroua", "Kousséri", "Mokolo", "Mora", "Yagoua"],
    "Centre": ["Yaoundé", "Mfou", "Obala", "Bafia", "Mbalmayo"],
    "Littoral": ["Douala", "Edéa", "Nkongsamba", "Loum", "Yabassi"],
    "Ouest": ["Bafoussam", "Dschang", "Foumban", "Mbouda", "Bangangté"],
    "Nord-Ouest": ["Bamenda", "Kumbo", "Wum", "Ndop", "Mbengwi"],
    "Sud-Ouest": ["Buea", "Limbe", "Kumba", "Mamfe", "Tiko"],
    "Est": ["Bertoua", "Batouri", "Abong-Mbang", "Yokadouma"],
    "Sud": ["Ebolowa", "Kribi", "Sangmélima", "Ambam"],
}

NOMS_FAMILLE = [
    "Ndi", "Bello", "Mbarga", "Tchatchouang", "Fofana", "Aboubakar", "Ngono",
    "Kamga", "Oumarou", "Essomba", "Moussa", "Fotso", "Hamadou", "Biya",
    "Ekani", "Sali", "Bouba", "Njoya", "Atangana", "Moumi", "Youssouf",
    "Tagne", "Mballa", "Nana", "Adamou", "Kouam", "Manga", "Ali",
    "Talla", "Djoumessi",
]

PRENOMS_M = [
    "Amadou", "Ibrahima", "Jean", "Paul", "Moussa", "Oumar", "Samuel", "Eric",
    "Issa", "Daniel", "Boubacar", "Alain", "Michel", "Joseph", "Abdoulaye",
    "Pierre", "Patrick", "Hassan", "David", "Emmanuel",
]

PRENOMS_F = [
    "Aïssatou", "Aminatou", "Marie", "Jeanne", "Fatima", "Hawa", "Claire",
    "Nadine", "Mariama", "Sophie", "Zainab", "Chantal", "Béatrice", "Ramatou",
    "Cécile", "Fadimatou", "Esther", "Julie", "Khadija", "Monique",
]

TYPES_RECITS = ["recit", "conte", "chant", "temoignage"]
LANGUES = ["français", "fulfulde", "ewondo", "duala", "ghomala", "hausa"]

TITRES_MODELES = [
    "Le chant de la fondation de {famille}",
    "Récit de la migration vers {ville}",
    "Conte du baobab sacré ({region})",
    "Témoignage des anciens de {famille}",
    "Mémoire orale de {prenom} {nom}",
    "Chant des moissons de {ville}",
]

# Répartition cible sur 6 générations (somme = 100 personnes par famille)
TAILLE_GENERATIONS = [6, 12, 18, 22, 22, 20]
ANNEES_BASE_GEN = [1875, 1900, 1925, 1950, 1975, 2000]


def generer_donnees(
    nb_personnes: int = 50000,
    nb_recits: int = 10000,
    nb_doublons_injectes: int = 100,
    seed: int = 42,
) -> dict:
    """
    Génère un jeu de données complet et reproductible.
    Retourne un dictionnaire contenant : familles, personnes, relations_parent,
    relations_mariage, relations_famille, recits.
    """
    rng = random.Random(seed)
    now_iso = datetime(2026, 11, 28, 12, 0, 0, tzinfo=timezone.utc).isoformat()

    nb_familles = max(1, nb_personnes // 100)
    familles = []
    personnes = []
    relations_parent = []   # (parent_id, enfant_id)
    relations_mariage = []  # (p1_id, p2_id, date_union)
    relations_famille = []  # (personne_id, famille_id)

    personne_idx = 0
    # Stocke quelques personnes réelles par génération pour l'injection de doublons
    candidats_doublons = []

    for f_idx in range(1, nb_familles + 1):
        famille_id = f"F{f_idx:04d}"
        nom_base = NOMS_FAMILLE[(f_idx - 1) % len(NOMS_FAMILLE)]
        region = REGIONS[(f_idx - 1) % len(REGIONS)]
        ville_origine = rng.choice(VILLES_PAR_REGION[region])

        familles.append({
            "_id": famille_id,
            "nom": f"Famille {nom_base} ({f_idx})",
            "origine": ville_origine,
            "region": region,
            "description": f"Lignée fictive {nom_base} originaire de {ville_origine} ({region}).",
        })

        # Génère 6 générations pour cette famille
        generations_ids: list[list[str]] = []
        couples_precedents: list[tuple[str, str]] = []

        for g_idx, taille_g in enumerate(TAILLE_GENERATIONS):
            if personne_idx >= nb_personnes - nb_doublons_injectes:
                break

            gen_courante: list[str] = []
            annee_base = ANNEES_BASE_GEN[g_idx]

            for pos in range(taille_g):
                if personne_idx >= nb_personnes - nb_doublons_injectes:
                    break

                personne_idx += 1
                pid = f"P{personne_idx:06d}"
                sexe = "M" if pos % 2 == 0 else "F"
                prenom = rng.choice(PRENOMS_M if sexe == "M" else PRENOMS_F)
                annee_naiss = annee_base + rng.randint(0, 14)
                mois_naiss = rng.randint(1, 12)
                jour_naiss = rng.randint(1, 28)
                date_naiss = f"{annee_naiss:04d}-{mois_naiss:02d}-{jour_naiss:02d}"

                est_decede = g_idx <= 2 or (g_idx == 3 and rng.random() < 0.4)
                date_deces = f"{annee_naiss + rng.randint(55, 85):04d}-06-15" if est_decede else None
                lieu_naiss = rng.choice(VILLES_PAR_REGION[region])

                doc_p = {
                    "_id": pid,
                    "nom": nom_base,
                    "prenom": prenom,
                    "sexe": sexe,
                    "date_naissance": date_naiss,
                    "annee_naissance": annee_naiss,
                    "lieu_naissance": lieu_naiss,
                    "date_deces": date_deces,
                    "lieu_deces": lieu_naiss if date_deces else None,
                    "biographie": f"Membre fictif de la génération {g_idx + 1} de la famille {nom_base}.",
                    "famille_id": famille_id,
                    "version": 1,
                    "statut": "actif",
                    "fusionnee_dans": None,
                    "date_creation": now_iso,
                    "date_maj": now_iso,
                }
                personnes.append(doc_p)
                relations_famille.append((pid, famille_id))
                gen_courante.append(pid)

                # Rattachement aux parents de la génération précédente
                parents_p = []
                if couples_precedents and g_idx > 0:
                    pere_id, mere_id = couples_precedents[pos % len(couples_precedents)]
                    relations_parent.append((pere_id, pid))
                    relations_parent.append((mere_id, pid))
                    parents_p = [pere_id, mere_id]

                if g_idx in (2, 3, 4) and len(candidats_doublons) < nb_doublons_injectes * 2:
                    candidats_doublons.append((doc_p, parents_p))

            # Formation de couples dans la génération courante (pour la génération suivante)
            nouveaux_couples = []
            for i in range(0, len(gen_courante) - 1, 2):
                p1, p2 = gen_courante[i], gen_courante[i + 1]
                date_union = f"{annee_base + 24:04d}-05-10"
                relations_mariage.append((p1, p2, date_union))
                nouveaux_couples.append((p1, p2))

            couples_precedents = nouveaux_couples
            generations_ids.append(gen_courante)

    # Injection contrôlée de doublons réalistes (même nom, prénom, date proche, mêmes parents)
    nb_a_injecter = min(nb_doublons_injectes, nb_personnes - personne_idx, len(candidats_doublons))
    for i in range(nb_a_injecter):
        orig, parents_orig = candidats_doublons[i]
        personne_idx += 1
        dup_id = f"P{personne_idx:06d}"
        annee_dup = orig["annee_naissance"] + rng.choice([-1, 0, 1])

        personnes.append({
            "_id": dup_id,
            "nom": orig["nom"],
            "prenom": orig["prenom"],
            "sexe": orig["sexe"],
            "date_naissance": f"{annee_dup:04d}{orig['date_naissance'][4:]}",
            "annee_naissance": annee_dup,
            "lieu_naissance": orig["lieu_naissance"],
            "date_deces": orig["date_deces"],
            "lieu_deces": orig["lieu_deces"],
            "biographie": f"Fiche potentiellement en doublon avec {orig['_id']}.",
            "famille_id": orig["famille_id"],
            "version": 1,
            "statut": "actif",
            "fusionnee_dans": None,
            "date_creation": now_iso,
            "date_maj": now_iso,
        })
        relations_famille.append((dup_id, orig["famille_id"]))
        for par_id in parents_orig:
            relations_parent.append((par_id, dup_id))

    # Génération des récits du patrimoine oral
    recits = []
    for r_idx in range(1, nb_recits + 1):
        rid = f"R{r_idx:05d}"
        fam = familles[(r_idx - 1) % len(familles)]
        auteur = personnes[rng.randrange(len(personnes))]
        associes = [auteur["_id"]]
        if len(personnes) > 1:
            associes.append(personnes[rng.randrange(len(personnes))]["_id"])

        modele = rng.choice(TITRES_MODELES)
        titre = modele.format(
            famille=fam["nom"],
            ville=fam["origine"],
            region=fam["region"],
            prenom=auteur["prenom"],
            nom=auteur["nom"],
        )
        type_r = rng.choice(TYPES_RECITS)
        langue = rng.choice(LANGUES)

        recits.append({
            "_id": rid,
            "titre": titre,
            "type": type_r,
            "contenu": (
                f"Patrimoine oral ({type_r}) transmis en {langue} au sein de {fam['nom']} "
                f"dans la région {fam['region']}. Récit fictif numéro {r_idx}."
            ),
            "langue": langue,
            "region": fam["region"],
            "auteur_id": auteur["_id"],
            "personnes_associees": list(dict.fromkeys(associes)),
            "famille_id": fam["_id"],
            "date_creation": now_iso,
        })

    return {
        "familles": familles,
        "personnes": personnes,
        "relations_parent": relations_parent,
        "relations_mariage": relations_mariage,
        "relations_famille": relations_famille,
        "recits": recits,
    }
