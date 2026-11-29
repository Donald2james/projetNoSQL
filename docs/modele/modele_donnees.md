# Modélisation des données – P19 : Généalogie, familles et patrimoine oral

## 1. Choix des bases de données (Exigence E1)

Le projet repose sur une **persistance polyglotte** combinant deux familles NoSQL complémentaires :

* **Neo4j (base orientée graphe — base principale)** : utilisée pour stocker les liens de parenté (`PARENT_DE`, `MARIE_A`, `APPARTIENT_A`) et exécuter efficacement les traversées récursives à profondeur variable (ascendants, descendants, cousins au degré *N*, ancêtre commun le plus proche).
* **MongoDB (base orientée documents — base secondaire en jeu de répliques à 3 nœuds)** : utilisée pour stocker les fiches détaillées des personnes, les familles, les récits du patrimoine oral (contes, chants, témoignages), les documents associés, les détections de doublons et la file d'événements (*Transactional Outbox*).

### Comparaison avec une solution relationnelle (SQL)
* **Ce que le relationnel ferait mieux** : intégrité référentielle stricte par clés étrangères (`FOREIGN KEY`) entre récits, documents et personnes, et transactions ACID natives multi-tables sans mécanisme de synchronisation externe.
* **Ce que le relationnel ferait moins bien** : les requêtes récursives sur un graphe familial (cousins au degré *N*, plus court chemin de parenté, ancêtre commun) nécessitent de nombreuses auto-jointures ou des CTE récursives (`WITH RECURSIVE`) coûteuses lorsque le volume atteint 50 000 personnes sur 6 générations ; de plus, les attributs variables des récits et documents s'adaptent moins naturellement qu'en modèle document.

---

## 2. Modèle graphe Neo4j

```mermaid
graph LR
    P1["Personne<br/>(id, nom, prenom, sexe, annee_naissance, version, statut)"]
    P2["Personne<br/>(id, nom, prenom, sexe, annee_naissance, version, statut)"]
    P3["Personne<br/>(id, nom, prenom, sexe, annee_naissance, version, statut)"]
    F["Famille<br/>(id, nom, region)"]

    P1 -->|PARENT_DE| P3
    P2 -->|PARENT_DE| P3
    P1 -->|MARIE_A date_union| P2
    P1 -->|APPARTIENT_A| F
    P3 -->|APPARTIENT_A| F
```

### Contraintes et index Neo4j
* Contrainte d'unicité sur `:Personne(id)`
* Contrainte d'unicité sur `:Famille(id)`
* Index sur `:Personne(nom, prenom)` pour accélérer la recherche nominative

---

## 3. Modèle documentaire MongoDB

Chaque document `personnes` et `familles` partage **exactement le même identifiant** (`_id` dans MongoDB = `id` dans Neo4j).

### Collection `personnes`
```json
{
  "_id": "uuid-personne",
  "nom": "Ndi",
  "prenom": "Amadou",
  "sexe": "M",
  "date_naissance": "1952-04-12",
  "lieu_naissance": "Ngaoundéré",
  "date_deces": null,
  "lieu_deces": null,
  "biographie": "Conteur traditionnel...",
  "famille_id": "uuid-famille",
  "version": 1,
  "statut": "actif",
  "fusionnee_dans": null,
  "date_creation": "2026-11-28T22:00:00Z",
  "date_maj": "2026-11-28T22:00:00Z"
}
```

### Collection `familles`
```json
{
  "_id": "uuid-famille",
  "nom": "Famille Ndi",
  "origine": "Adamaoua",
  "region": "Adamaoua",
  "description": "Lignée originaire de Ngaoundéré."
}
```

### Collection `recits`
```json
{
  "_id": "uuid-recit",
  "titre": "Le chant des anciens",
  "type": "chant",
  "contenu": "Texte intégral du chant...",
  "langue": "fulfulde",
  "region": "Adamaoua",
  "auteur_id": "uuid-personne",
  "personnes_associees": ["uuid-personne-1", "uuid-personne-2"],
  "famille_id": "uuid-famille",
  "date_creation": "2026-11-28T22:00:00Z"
}
```

### Collection `documents`
```json
{
  "_id": "uuid-document",
  "nom": "Acte de naissance",
  "type": "acte",
  "chemin_fichier": "archives/acte_001.pdf",
  "personne_id": "uuid-personne",
  "famille_id": "uuid-famille",
  "date_ajout": "2026-11-28T22:00:00Z"
}
```

### Collection `doublons`
```json
{
  "_id": "uuid-doublon",
  "personne_1_id": "uuid-p1",
  "personne_2_id": "uuid-p2",
  "score_similarite": 0.92,
  "criteres": ["meme_nom", "date_proche", "parents_communs"],
  "statut": "en_attente",
  "date_detection": "2026-11-28T22:00:00Z"
}
```

### Collection `evenements` (Transactional Outbox)
```json
{
  "_id": "uuid-event",
  "type_evenement": "PERSONNE_CREEE",
  "donnees": { "id": "uuid-personne", "nom": "Ndi", "prenom": "Amadou" },
  "statut": "en_attente",
  "tentatives": 0,
  "erreur": null,
  "date_creation": "2026-11-28T22:00:00Z",
  "date_traitement": null
}
```

---

## 4. Les 8 requêtes métier (Exigence E2)

| Code | Description | Base cible |
| :--- | :--- | :--- |
| **Q1** | Ascendants d'une personne sur 4 générations | Neo4j |
| **Q2** | Descendants d'une personne | Neo4j |
| **Q3** | Cousins au degré *N* d'une personne | Neo4j |
| **Q4** | Ancêtre commun le plus proche entre deux personnes | Neo4j |
| **Q5** | Récits et patrimoine oral d'une famille | MongoDB |
| **Q6** | Recherche multicritère de personnes (nom, prénom, lieu, famille) | MongoDB |
| **Q7** | Détection de doublons potentiels (nom, dates proches, parents communs) | MongoDB + Neo4j |
| **Q8** | Lien de parenté le plus court entre deux personnes | Neo4j |
