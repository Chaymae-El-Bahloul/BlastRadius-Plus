# Répartition des tâches et plan détaillé

Ce document est la référence de l'équipe : qui fait quoi, dans quel ordre, et quels fichiers s'échangent les rôles.

**Situation au 24 novembre 2026 :** le dépôt et le README existent, aucune donnée n'est encore récupérée. Il reste environ **8 semaines** jusqu'à mi-janvier. Le plan est donc compressé et le périmètre volontairement réduit (npm d'abord). **À recaler avec la date réelle de soutenance et les examens.**

---

## 1. Rôles

| Personne | Rôle | Livre à | Relit le code de |
|---|---|---|---|
| **Khadija** | Données et ingestion | Samah (fichiers Parquet) | Chaymae |
| **Samah** | Graphe, algorithmes, simulation | Chaymae (résultats JSON) | Khadija |
| **Chaymae** | Visualisation et API | Tout le monde (démo) | Samah |

Responsabilités partagées : cadrage, rapport, soutenance.

## 2. Contrats entre les rôles

Pour que personne n'attende personne, on se met d'accord **dès cette semaine** sur trois formats. Chacun peut ensuite travailler avec des données factices.

### 2.1 Khadija → Samah : fichiers Parquet

| Fichier | Colonnes minimales |
|---|---|
| `packages.parquet` | `package_id, ecosystem, name, latest_version, dependents_direct, first_published, repo_url` |
| `edges.parquet` | `dependent_id, dependency_id` (a dépend de b) |
| `vulnerabilities.parquet` | `vuln_id, package_id, severity, published, fixed_version` |
| `scores.parquet` | `package_id, scorecard_overall, scored_at` |

### 2.2 Samah → Chaymae : résultat de simulation (JSON)

Exemple de format (valeurs fictives) :

```json
{
  "strategy": "risk_weighted",
  "budget": 0.01,
  "runs": 100,
  "protected_pct": { "mean": 0.0, "ci95": [0.0, 0.0] },
  "timeline": [
    { "t": 0, "compromised": 1, "audited": 0, "healthy": 999 },
    { "t": 1, "compromised": 4, "audited": 0, "healthy": 996 }
  ]
}
```

### 2.3 API (Chaymae) : endpoints visés

| Méthode | Route | Rôle |
|---|---|---|
| GET | `/health` | Vérifier que l'API tourne |
| GET | `/graph/sample?limit=` | Sous-graphe pour l'affichage |
| GET | `/packages/{name}` | Fiche d'un paquet (dépendants, score, vulnérabilités) |
| GET | `/strategies` | Liste des stratégies disponibles |
| POST | `/simulate` | Lance une simulation `{strategy, budget}` |
| GET | `/results/comparison` | Courbes de comparaison des stratégies |

---

## 3. Plan semaine par semaine

### S1 · 24-30 novembre : cadrage et premiers contacts

**Équipe**
- [ ] Réunion de cadrage (1 h) : relire README, valider périmètre, définitions (« protégé », « budget d'audit »), formats du §2
- [ ] Valider avec l'encadrant : npm seul, Log4Shell en option (Maven), `xz` en qualitatif
- [ ] Créer les issues GitHub (§5) et le tableau GitHub Projects
- [ ] Créer la branche `develop`, protéger `main`

**Khadija**
- [ ] Compte Google Cloud, accès à BigQuery, explorer `bigquery-public-data.deps_dev_v1` (schéma, aperçu, **dry-run pour estimer le coût avant chaque requête**)
- [ ] Télécharger le dump OSV npm et le lire avec Polars
- [ ] Tester l'API deps.dev sur 5 à 10 paquets (`express`, `left-pad`, `lodash`...)
- [ ] Documenter le schéma brut dans `data/README.md`

**Samah**
- [ ] Lancer Neo4j avec `docker compose up -d neo4j`
- [ ] Apprendre les bases de Cypher sur un mini-graphe de 10 paquets
- [ ] Générer un **graphe synthétique** (réseau sans échelle, ex. Barabási-Albert, 5 000 nœuds)
- [ ] Prototyper le modèle de cascade et les 4 stratégies **sur ce graphe synthétique** (ça débloque tout sans attendre les données)

**Chaymae**
- [ ] Squelette FastAPI avec `/health` et un endpoint renvoyant un JSON factice
- [ ] Prototype Sigma.js affichant un petit graphe depuis un JSON
- [ ] Choisir Sigma.js ou Cosmograph (Sigma.js par défaut, Cosmograph si le rendu est trop lent)

**Livrable S1 :** docker lancé chez les 3, OSV téléchargé, prototype de simulation qui tourne, page web qui affiche un petit graphe.

### S2 · 1-7 décembre : échantillon exploitable (jalon J1)

**Khadija**
- [ ] Extraire un échantillon de **20 000 à 50 000 paquets** : prendre les paquets les plus utilisés **et leurs voisins** (un tirage purement aléatoire casse le graphe et supprime les arêtes)
- [ ] Nettoyer avec Polars, produire `packages.parquet` et `edges.parquet`
- [ ] Joindre OSV, produire `vulnerabilities.parquet`
- [ ] Contrôles qualité : doublons, valeurs nulles, arêtes orphelines, boucles

**Samah**
- [ ] Script d'import Parquet → Neo4j (contrainte d'unicité, import par lots avec `UNWIND`)
- [ ] Requêtes de validation (top paquets par dépendants : `express`, `lodash`... ressortent-ils ?)
- [ ] Faire lire les Parquet par la simulation avec igraph

**Chaymae**
- [ ] Endpoints sur données factices, puis `/graph/sample`
- [ ] Frontend : couleurs par état (sain, compromis, audité), contrôles stratégie et budget (pas encore branchés)

**J1 (7 déc.) :** échantillon Parquet propre, importé dans Neo4j, requêtes de validation OK.

### S3 · 8-14 décembre : score de risque

**Khadija**
- [ ] Scorecard : joindre les scores via l'URL du dépôt, produire `scores.parquet`
- [ ] Récupérer les dates de publication des versions (nécessaire à la validation historique)
- [ ] Agrandir l'échantillon (100 000 à 200 000 paquets) si les temps de traitement le permettent

**Samah**
- [ ] Métriques : degré, PageRank, dépendants transitifs
- [ ] Score de risque v1 (README §6.1)
- [ ] Stratégies sur le vrai graphe, premières simulations (10 runs), calibrage de *p*

**Chaymae**
- [ ] Brancher `/graph/sample` et `/packages/{name}` sur Neo4j
- [ ] Afficher la fiche d'un paquet au clic

### S4 · 15-21 décembre : comparaison des stratégies (jalon J2)

**Khadija**
- [ ] Passage à l'échelle (graphe npm complet si faisable), Parquet propre et documenté
- [ ] Rapport de qualité des données (taux de valeurs manquantes, couverture Scorecard)
- [ ] Rédiger la section « Données » du rapport

**Samah**
- [ ] Recherche en grille des poids `w1, w2, w3`
- [ ] Monte Carlo 50 à 100 runs, budgets 0,1 / 1 / 3 / 5 %
- [ ] Courbes de comparaison avec intervalles de confiance
- [ ] Modèle de diffusion du correctif (RQ2)

**Chaymae**
- [ ] `/simulate` appelle le module de simulation et renvoie le JSON du §2.2
- [ ] Animation de la propagation (timeline)

**J2 (21 déc.) :** graphe, score de risque et comparaison des 4 stratégies fonctionnent sur l'échantillon.

### S5 · 22-28 décembre : semaine allégée (réserve)

Semaine tampon (fêtes, examens, retard accumulé).

- [ ] **Khadija** : préparer les données historiques pour la validation (versions publiées avant chaque incident)
- [ ] **Samah** : résultats sur le graphe le plus grand, analyse de sensibilité sur *p*
- [ ] **Chaymae** : panneau interactif complet, graphique de comparaison dans l'interface

### S6 · 29 décembre - 4 janvier : validation et démo (jalon J3)

- [ ] **Khadija** : pipeline de reconstruction « état avant incident », figures pour la section Données
- [ ] **Samah** : validation historique (rang des paquets impliqués), expériences finales, tests unitaires
- [ ] **Chaymae** : démo de bout en bout, `docker compose` pour API et frontend, **vidéo de secours de la démo**

**J3 (4 jan.) :** démo de bout en bout et résultats finaux figés (tag `v0.9`).

### S7 · 5-11 janvier : rapport

- [ ] **Khadija** : sections Données et Méthodologie des données
- [ ] **Samah** : sections Modèles, Résultats, Discussion, Limites
- [ ] **Chaymae** : sections Architecture, Interface, Démo
- [ ] **Tous** : relecture croisée, début des slides

> Écrire le rapport **au fil de l'eau** dès S3 évite le piège de tout rédiger en S7.

### S8 · 12-18 janvier : finalisation (jalon J4)

- [ ] Répétitions de la soutenance (2 passages minimum, chronométrés)
- [ ] Gel du code, tag `v1.0`
- [ ] README final avec les vrais résultats (§7)
- [ ] Test « machine vierge » : cloner le dépôt et suivre le README de zéro sur un autre ordinateur
- [ ] Vidéo de démo à jour

---

## 4. Cette semaine, jour par jour (24-30 novembre)

| Jour | À faire |
|---|---|
| **Mar. 24** | Copier les fichiers fournis dans le dépôt (README, `docs/`, `docker-compose.yml`, `.gitignore`, `requirements.txt`, `.env.example`), commit sur `develop`. Prévoir la réunion de cadrage. |
| **Mer. 25** | Réunion de cadrage (1 h). Créer les issues et le tableau de bord. Envoyer un message à l'encadrant pour valider le périmètre. |
| **Jeu. 26** | Khadija : BigQuery + OSV. Samah : Docker Neo4j + graphe synthétique. Chaymae : squelette FastAPI. |
| **Ven. 27** | Khadija : API deps.dev sur 5-10 paquets. Samah : cascade sur le graphe synthétique. Chaymae : Sigma.js avec un JSON jouet. |
| **Sam.-Dim. 28-29** | Repos ou rattrapage. |
| **Lun. 30** | Point de 15 min : montrer ce qui tourne, ajuster le plan de S2. |

---

## 5. Issues GitHub à créer

Labels suggérés : `data`, `graph`, `simulation`, `api`, `frontend`, `docs`.

| # | Titre | Label | Responsable | Semaine |
|---|---|---|---|---|
| 1 | Valider le périmètre avec l'encadrant | docs | Tous | S1 |
| 2 | Accès BigQuery et exploration de `deps_dev_v1` | data | Khadija | S1 |
| 3 | Télécharger et lire le dump OSV npm | data | Khadija | S1 |
| 4 | Docker Compose Neo4j opérationnel | graph | Samah | S1 |
| 5 | Graphe synthétique + prototype de cascade | simulation | Samah | S1 |
| 6 | Squelette FastAPI (`/health`) | api | Chaymae | S1 |
| 7 | Prototype Sigma.js avec JSON jouet | frontend | Chaymae | S1 |
| 8 | Extraction de l'échantillon npm (top + voisins) | data | Khadija | S2 |
| 9 | Nettoyage Polars et export Parquet | data | Khadija | S2 |
| 10 | Import Parquet → Neo4j | graph | Samah | S2 |
| 11 | Endpoint `/graph/sample` | api | Chaymae | S2 |
| 12 | Jointure OpenSSF Scorecard | data | Khadija | S3 |
| 13 | Métriques de graphe et score de risque v1 | graph | Samah | S3 |
| 14 | Implémenter les 4 stratégies d'audit | simulation | Samah | S3 |
| 15 | Monte Carlo et courbes de comparaison | simulation | Samah | S4 |
| 16 | Modèle de diffusion du correctif | simulation | Samah | S4 |
| 17 | Endpoint `/simulate` | api | Chaymae | S4 |
| 18 | Animation de la propagation | frontend | Chaymae | S4 |
| 19 | Validation sur incidents historiques | simulation | Samah + Khadija | S6 |
| 20 | Démo de bout en bout et vidéo de secours | frontend | Chaymae | S6 |
| 21 | Rapport (sections par personne) | docs | Tous | S7 |
| 22 | Soutenance : slides et répétitions | docs | Tous | S8 |

---

## 6. Règles de travail

**Une tâche est terminée quand :**
1. le code est dans une Pull Request relue et fusionnée dans `develop` ;
2. il tourne depuis un clone propre en suivant le README ;
3. il y a au moins un test simple ou une requête de vérification ;
4. la documentation (`data/README.md`, README, docstring) est à jour.

**Rituels :**
- Point de 15 minutes chaque lundi : fait, bloqué, prévu.
- Un blocage de plus de 2 heures se signale tout de suite dans le groupe.
- Les fichiers de données se partagent par un dossier Drive commun, jamais par Git.

---

## 7. Risques et plans B

| Risque | Plan B |
|---|---|
| BigQuery trop long, quota ou coût | Utiliser l'API deps.dev depuis une liste de paquets de départ (exploration en largeur), échantillon plus petit |
| Pas de snapshot historique avant les incidents | Reconstruire l'état avant incident à partir des dates de publication des versions |
| Import Neo4j lent | Utiliser `neo4j-admin import` ou réduire l'échantillon ; les simulations tournent de toute façon dans igraph |
| Simulations trop lentes en Python pur | Travailler sur 100 000 à 200 000 nœuds, vectoriser avec NumPy / igraph, moins de runs pour les tests |
| Interface trop lourde | N'afficher qu'un sous-graphe de quelques milliers de nœuds |
| Retard général | Couper PyPI et Maven, garder npm + 4 stratégies + une démo simple |
| Membre indisponible (examens, maladie) | La revue croisée garantit qu'une autre personne connaît chaque partie |
| Dérive du périmètre | Toute nouvelle idée passe par une issue et n'est acceptée que si elle ne retarde pas J3 |
