<p align="center">
  <img src="docs/images/banner.svg" alt="BlastRadius+" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="Neo4j" src="https://img.shields.io/badge/Neo4j-5-008CC1?logo=neo4j&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-API-009688?logo=fastapi&logoColor=white">
  <img alt="Polars" src="https://img.shields.io/badge/Polars-Parquet-CD792C">
  <img alt="Licence" src="https://img.shields.io/badge/Licence-MIT-green">
  <img alt="Statut" src="https://img.shields.io/badge/Statut-en%20d%C3%A9veloppement-orange">
</p>

<p align="center"><b>Moins de paquets à auditer = plus de sécurité pour tous.</b></p>

<p align="center">
  <a href="https://samah-boudallaa.github.io/blastradius-demo/"><b> Ouvrir le tableau de bord interactif</b></a>
  &nbsp;·&nbsp; <a href="docs/TASKS.md">Plan de tâches</a>
  &nbsp;·&nbsp; <a href="docs/GIT_STRUCTURE.md">Structure Git</a>
</p>

BlastRadius+ est un projet **Big Data** qui modélise l'écosystème des dépendances logicielles sous forme de **graphe**, simule la propagation d'une vulnérabilité (ou d'un correctif) et **compare des stratégies d'audit à budget égal**.

> **Projet académique** · module *Big Data*, Semestre 5 · Bachelor SD · année 2026-2027.

---

## Sommaire

1. [Contexte académique](#1-contexte-académique)
2. [Questions de recherche et hypothèses](#2-questions-de-recherche-et-hypothèses)
3. [Périmètre](#3-périmètre)
4. [Architecture](#4-architecture)
5. [Données](#5-données)
6. [Méthodologie](#6-méthodologie)
7. [Résultats](#7-résultats)
8. [Roadmap](#8-roadmap)
9. [Tableau de bord interactif](#9-tableau-de-bord-interactif)
10. [Équipe et organisation](#10-équipe-et-organisation)
11. [Stack technique](#11-stack-technique)
12. [Structure du dépôt](#12-structure-du-dépôt)
13. [Installation et démarrage rapide](#13-installation-et-démarrage-rapide)
14. [Workflow Git et qualité](#14-workflow-git-et-qualité)
15. [Limites et menaces à la validité](#15-limites-et-menaces-à-la-validité)
16. [Références et licences](#16-références-et-licences)

---

## 1. Contexte académique

| | |
|---|---|
| **Module** | Big Data |
| **Niveau** | Bachelor SD, Semestre 5 |
| **Encadrant** | Pr. Mohamed Boussakssou |
| **Établissement** | École Supérieure de Technologie |
| **Période** | Octobre 2026 → Janvier 2027 |

## 2. Questions de recherche et hypothèses

**RQ1.** Si l'on devait auditer seulement **100 paquets** sur des millions, lesquels protégeraient le plus l'écosystème logiciel ?

**RQ2.** À quelle vitesse un correctif de sécurité se propage-t-il réellement dans le graphe ?

Hypothèses testables :

| # | Hypothèse | Comment on la teste |
|---|---|---|
| H1 | À budget égal, la stratégie **risque pondéré** protège plus que centralité, popularité et aléatoire. | Comparaison des 4 stratégies pour des budgets de 0,1 %, 1 %, 3 % et 5 %. |
| H2 | Les gains sont à **rendements décroissants** : les premiers paquets audités apportent l'essentiel de la protection. | Forme de la courbe protection = f(budget). |
| H3 | Le temps de diffusion d'un correctif est dominé par une **longue traîne** de paquets qui se mettent à jour lentement. | Distribution des délais de propagation du correctif. |

## 3. Périmètre

| Dans le périmètre | Extension si le temps le permet | Hors périmètre |
|---|---|---|
| Écosystème **npm** (graphe principal) | Maven (pour Log4Shell) | Analyse du code source |
| Vulnérabilités OSV, scores OpenSSF Scorecard | PyPI | Détection de malware |
| 4 stratégies d'audit | | Cas `xz` (hors npm/PyPI/Maven), traité en étude qualitative |
| 2 modèles : compromission et diffusion du correctif | | |
| API + visualisation interactive | | |

> Un écosystème bien traité vaut mieux que trois à moitié. L'architecture reste générique (`ecosystem` est une colonne de chaque table) pour pouvoir ajouter PyPI ou Maven.

## 4. Architecture

<p align="center">
  <img src="docs/images/architecture.svg" alt="Architecture du pipeline" width="100%">
</p>

| Étape | Rôle | Technologies | Responsable |
|---|---|---|---|
| 1. Sources | Dépendances, vulnérabilités, scores de sécurité | deps.dev, OSV, OpenSSF Scorecard | Khadija |
| 2. Préparation | Nettoyage, transformation, stockage colonnaire | Polars, Parquet | Khadija |
| 3. Graphe | Modélisation, métriques, requêtes | Neo4j, Cypher | Samah |
| 4. Simulation | Cascades, stratégies, mesure d'impact | igraph, NetworkX | Samah |
| 5. Visualisation | Exploration, animation, interface web | FastAPI, Sigma.js | Chaymae |

## 5. Données

### 5.1 Sources

| Source | Contenu | Accès |
|---|---|---|
| [deps.dev](https://deps.dev) (Google) | Graphe de dépendances npm, versions, dates de publication, projets liés | Dataset BigQuery public `deps_dev_v1` ou API |
| [OSV.dev](https://osv.dev) | Vulnérabilités par paquet, versions corrigées | Dump JSON par écosystème (voir [`data/README.md`](data/README.md)) |
| [OpenSSF Scorecard](https://securityscorecards.dev) | Score de sécurité par projet (0 à 10) | API ou données liées via deps.dev |

Les données brutes ne sont **jamais versionnées**. Le détail du téléchargement est dans [`data/README.md`](data/README.md).

### 5.2 Schéma des tables Parquet

```mermaid
erDiagram
    PACKAGES ||--o{ EDGES : "dependent"
    PACKAGES ||--o{ EDGES : "dependency"
    PACKAGES ||--o{ VULNERABILITIES : "affecté par"
    PACKAGES ||--o| SCORES : "noté par"

    PACKAGES {
        string package_id PK
        string ecosystem
        string name
        string latest_version
        int dependents_direct
        int dependents_transitive
        date first_published
        string repo_url
    }
    EDGES {
        string dependent_id FK
        string dependency_id FK
    }
    VULNERABILITIES {
        string vuln_id
        string package_id FK
        float severity
        date published
        string fixed_version
    }
    SCORES {
        string package_id FK
        float scorecard_overall
        date scored_at
    }
```

### 5.3 Modèle Neo4j

- Nœud : `(:Package {id, ecosystem, name, risk_score, pagerank, ...})`
- Relation : `(a:Package)-[:DEPENDS_ON]->(b:Package)` signifie « **a dépend de b** ».
- Une compromission de `b` se propage donc **à rebours** de la relation, vers `a`.

```cypher
CREATE CONSTRAINT pkg_id IF NOT EXISTS FOR (p:Package) REQUIRE p.id IS UNIQUE;

// Top 10 des paquets par nombre de dépendants directs
MATCH (p:Package)<-[:DEPENDS_ON]-(d)
RETURN p.name, count(d) AS dependants
ORDER BY dependants DESC LIMIT 10;
```

## 6. Méthodologie

### 6.1 Score de risque

Pour chaque paquet *p*, le score de risque combine trois composantes normalisées dans [0, 1] :

```
risque(p) = w1 · impact(p) + w2 · vulnérabilité(p) + w3 · (1 − sécurité(p))
```

| Composante | Définition envisagée |
|---|---|
| `impact` | Nombre de dépendants transitifs (ou PageRank sur le graphe inversé) |
| `vulnérabilité` | Nombre et sévérité des vulnérabilités OSV connues |
| `sécurité` | Score OpenSSF Scorecard normalisé (un score faible augmente le risque) |

Les poids `w1, w2, w3` sont choisis par une recherche en grille, puis **figés avant** la validation historique pour éviter toute fuite d'information.

### 6.2 Modèle de cascade (compromission)

<p align="center">
  <img src="docs/images/cascade.svg" alt="Modèle de cascade avec et sans audit" width="100%">
</p>

- Chaque paquet est dans l'un des états **sain**, **compromis** ou **audité (immunisé)**.
- À chaque pas de temps, un paquet compromis infecte chacun de ses dépendants sains avec une probabilité *p*.
- Un paquet audité **ne peut pas être infecté et ne transmet pas** : il coupe la propagation.
- Le point d'origine est tiré parmi les paquets vulnérables (tirage pondéré, graine fixée).

### 6.3 Modèle de diffusion du correctif (RQ2)

Un correctif est publié sur un paquet à l'instant 0. Chaque dépendant adopte la nouvelle version avec une probabilité *q* par pas de temps (éventuellement dépendante de son activité). On mesure le **délai d'adoption** (médiane, 90e percentile) et la forme de la distribution.

### 6.4 Protocole expérimental

| Élément | Valeur |
|---|---|
| Stratégies | Risque pondéré, centralité, popularité, aléatoire |
| Budgets d'audit | 0,1 %, 1 %, 3 %, 5 % des paquets |
| Répétitions | 50 à 100 simulations Monte Carlo par configuration, graines enregistrées |
| Protection | `1 − E[nb de compromis avec audit] / E[nb de compromis sans audit]` |
| Vitesse | Temps pour atteindre 50 % et 90 % de la contamination finale |
| Incertitude | Intervalle de confiance à 95 % sur chaque courbe |

### 6.5 Validation sur incidents historiques

On vérifie que le classement de risque, calculé avec les données **disponibles avant l'incident**, aurait placé les paquets concernés en haut de la liste.

| Incident | Écosystème | Rôle dans le projet |
|---|---|---|
| `event-stream` (2018) | npm | Validation principale |
| `left-pad` (2016) | npm | Validation principale |
| Autres incidents npm (ex. `ua-parser-js`, `colors`, `node-ipc`) | npm | Validation complémentaire |
| Log4Shell / `log4j` (2021) | Maven | Extension si Maven est ajouté |
| `xz` (2024) | hors graphe | Étude qualitative |

> Les résultats chiffrés seront ajoutés ici après les simulations.

## 7. Résultats

> À compléter. Les valeurs ci-dessous seront remplacées par les résultats réels des expériences.

| Stratégie | Budget 0,1 % | Budget 1 % | Budget 3 % | Budget 5 % |
|---|---|---|---|---|
| Risque pondéré | à venir | à venir | à venir | à venir |
| Centralité | à venir | à venir | à venir | à venir |
| Popularité | à venir | à venir | à venir | à venir |
| Aléatoire | à venir | à venir | à venir | à venir |

Figures prévues dans `docs/images/results/` : comparaison des stratégies, distribution des délais de correctif, classement des incidents historiques.

## 8. Roadmap

<p align="center">
  <img src="docs/images/roadmap.svg" alt="Roadmap du projet" width="100%">
</p>

| Jalon | Date | Livrable |
|---|---|---|
| **J1** | 7 déc. 2026 | Échantillon Parquet propre, importé dans Neo4j |
| **J2** | 21 déc. 2026 | Graphe + score de risque + comparaison des 4 stratégies sur l'échantillon |
| **J3** | 4 jan. 2027 | Démo de bout en bout (API + interface) et résultats finaux figés |
| **J4** | 18 jan. 2027 | Rapport, slides, démo et README finaux |

Le détail tâche par tâche est dans [`docs/TASKS.md`](docs/TASKS.md).

### Avancement

- [x] Dépôt, README, structure
- [ ] Cadrage et définitions validés avec l'encadrant
- [ ] Données : échantillon npm + OSV + Scorecard
- [ ] Neo4j : import et requêtes de validation
- [ ] Score de risque et 4 stratégies
- [ ] Simulations Monte Carlo et courbes
- [ ] API FastAPI
- [ ] Interface interactive
- [ ] Validation historique
- [ ] Rapport et soutenance

## 9. Tableau de bord interactif

Une page web sans installation, qui regroupe les visuels du projet de façon interactive :

| Onglet | Contenu |
|---|---|
| Roadmap | Gantt filtrable par personne, détail de chaque tâche au clic |
| Architecture | Les 5 étapes du pipeline cliquables (technos, responsable, dossier) |
| Simulation | Mini-simulateur de cascade sur un graphe jouet : stratégie, budget, probabilité de propagation, animation, comparaison des 4 stratégies |
| Équipe & Git | Dossiers de chaque membre et commandes de création copiables |

- **En ligne** : `https://<username>.github.io/blastradius-plus/dashboard/` (voir ci-dessous pour l'activer). Remplacez `<username>` par votre compte ou organisation GitHub.
- **En local** : ouvrir [`docs/dashboard/index.html`](docs/dashboard/index.html) dans un navigateur.

> Le simulateur du tableau de bord travaille sur un graphe synthétique : ses chiffres sont **illustratifs**. Les vrais résultats viendront des simulations sur les données npm (section 7).

**Activer GitHub Pages** : Settings → Pages → *Deploy from a branch* → branche `main`, dossier `/docs` → Save. Le dépôt doit être public (ou avoir un plan qui autorise Pages en privé). L'adresse apparaît après une à deux minutes.

---

## 10. Équipe et organisation

<p align="center">
  <img src="docs/images/team.svg" alt="Équipe" width="100%">
</p>

| Nom | Rôle | Relecture du code de |
|---|---|---|
| Khadija El Basri | Données et ingestion | Chaymae |
| Samah Boudallaa | Graphe, algorithmes et simulation | Khadija |
| Chaymae El Bahloul | Visualisation et API | Samah |

Point d'équipe de 15 minutes chaque semaine, avancement suivi dans les issues et le tableau GitHub Projects.

## 11. Stack technique

| Couche | Outils |
|---|---|
| Langage | Python 3.11+ |
| Données | Polars, Parquet (PyArrow), BigQuery (extraction) |
| Base de graphe | Neo4j 5 (Docker) |
| Analyse | igraph (calculs lourds), NetworkX (prototypage) |
| API | FastAPI, Uvicorn |
| Frontend | Sigma.js (graphology) ou Cosmograph |
| Infra | Docker Compose |
| Qualité | pytest, ruff |

## 12. Structure du dépôt

```
blastradius-plus/
├── data/
│   ├── raw/              # données brutes (non versionnées)
│   ├── processed/        # fichiers Parquet (non versionnés)
│   └── README.md         # comment télécharger / reconstruire les données
├── src/blastradius/
│   ├── ingestion/        # collecte deps.dev / OSV / OpenSSF
│   ├── processing/       # nettoyage + conversion Parquet
│   ├── graph/            # chargement Neo4j + requêtes Cypher
│   ├── simulation/       # modèles de cascade et de correctif
│   ├── strategies/       # stratégies d'audit
│   └── api/              # FastAPI
├── frontend/             # visualisation interactive
├── notebooks/            # exploration et analyses
├── tests/
├── docs/
│   ├── TASKS.md          # répartition et plan détaillé
│   ├── GIT_STRUCTURE.md  # propriété des dossiers, branches, CODEOWNERS
│   ├── dashboard/        # tableau de bord interactif (GitHub Pages)
│   ├── demo/             # captures et vidéo de secours
│   └── images/           # schémas SVG et figures de résultats
├── results/              # sorties JSON des simulations
├── scripts/              # scripts utilitaires
├── .github/              # CODEOWNERS, modèle de Pull Request
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

## 13. Installation et démarrage rapide

### Prérequis

- Python 3.11+
- Docker et Docker Compose
- Node.js 18+ (frontend)
- Un compte Google Cloud gratuit (extraction BigQuery, voir `data/README.md`)

### Démarrage

```bash
git clone https://github.com/<username>/blastradius-plus.git
cd blastradius-plus

# Environnement Python
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt

# Configuration
cp .env.example .env             # puis choisir un mot de passe Neo4j

# Neo4j (interface : http://localhost:7474)
docker compose up -d neo4j
```

Pipeline (les modules sont ajoutés au fil des jalons, voir la roadmap) :

```bash
python -m blastradius.ingestion     # J1
python -m blastradius.processing    # J1
python -m blastradius.graph         # J1-J2
uvicorn blastradius.api.main:app --reload   # J2-J3
```

Tests et qualité :

```bash
pytest
ruff check .
```

## 14. Workflow Git et qualité

- `main` : version stable, protégée.
- `develop` : intégration.
- `feature/<nom>` : une branche par fonctionnalité (`feature/ingestion`, `feature/graph`, `feature/frontend`...).
- Toute modification passe par une **Pull Request relue** par la personne indiquée dans le tableau de l'équipe.
- Commits : `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`.
- Les simulations sont **reproductibles** : graine aléatoire et paramètres enregistrés avec chaque résultat.
- Jamais de données lourdes ni de mots de passe dans Git (`.gitignore`, `.env`).

### Propriété des dossiers

| Dossiers | Propriétaire | Relue par |
|---|---|---|
| `ingestion/`, `processing/`, `data/`, `scripts/`, `notebooks/01_*` | Khadija | Samah |
| `graph/`, `strategies/`, `simulation/`, `results/`, `notebooks/02_*`, `notebooks/03_*` | Samah | Chaymae |
| `api/`, `frontend/`, `docs/demo/`, `docs/dashboard/` | Chaymae | Khadija |

Commandes de création, mise en route des branches et `CODEOWNERS` : voir [`docs/GIT_STRUCTURE.md`](docs/GIT_STRUCTURE.md).

## 15. Limites et menaces à la validité

- **Historique des données** : retrouver l'état du graphe avant un incident dépend des snapshots disponibles. Plan B : reconstruire l'état à partir des dates de publication des versions.
- **Modèle simplifié** : la probabilité de propagation *p* est un paramètre, pas une mesure. On fait une analyse de sensibilité plutôt que de défendre une valeur unique.
- **Scorecard partiel** : tous les paquets n'ont pas de score. Les valeurs manquantes sont traitées explicitement (imputation ou exclusion, à documenter).
- **Vulnérabilités connues** : OSV ne contient que ce qui est déjà découvert, ce qui peut biaiser le score de risque.
- **Échantillonnage** : un sous-graphe peut déformer les métriques de centralité. On compare les résultats échantillon / graphe plus large.
- **Un seul écosystème** : les conclusions valent pour npm et ne se généralisent pas automatiquement.

## 16. Références et licences

- deps.dev : <https://deps.dev>
- OSV : <https://osv.dev>
- OpenSSF Scorecard : <https://securityscorecards.dev>
- Neo4j : <https://neo4j.com>

Projet distribué sous licence MIT. Voir [`LICENSE`](LICENSE). Les données collectées (deps.dev, OSV, OpenSSF Scorecard) restent soumises aux licences et conditions d'utilisation de leurs sources respectives.

---

<p align="center"><b>Moins de paquets à auditer = plus de sécurité pour tous.</b></p>

## Import Neo4j

Prérequis : `packages.parquet` et `edges.parquet` dans `data/processed/`,
les paquets Python `neo4j` et `pyarrow`, Neo4j démarré et `NEO4J_PASSWORD` défini.

```bash
docker compose up -d neo4j
python src/blastradius/graph/import_neo4j.py
```

`A -[:DEPENDS_ON]-> B` : A dépend de B.
Requêtes de contrôle : `src/blastradius/graph/validation.cypher`.
Le script ne supprime pas les anciennes données : utiliser une base de test
vide lorsque les fichiers changent.
