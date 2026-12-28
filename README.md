<p align="center">
  <img src="docs/images/readme/banner.svg" alt="BlastRadius+ : analyse du risque de propagation dans les dépendances npm" width="100%">
</p>

<p align="center">
  <img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="Données" src="https://img.shields.io/badge/Donn%C3%A9es-Polars%20%7C%20Parquet-CD792C">
  <img alt="ML" src="https://img.shields.io/badge/ML-scikit--learn-F7931E">
  <img alt="API" src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white">
  <img alt="Interface" src="https://img.shields.io/badge/Interface-Vite%20%7C%20Sigma.js-8B5CF6">
  <img alt="Licence" src="https://img.shields.io/badge/Licence-MIT-green">
</p>

<p align="center"><b>Moins de paquets à auditer = plus de sécurité pour tous.</b></p>

**BlastRadius+** est un projet Big Data qui modélise un **échantillon** des dépendances npm sous forme de graphe, simule la propagation d'une compromission et la diffusion d'un correctif, puis **compare quatre stratégies d'audit à budget égal**.

| Nœuds du graphe | Relations de dépendance | Nœuds avec au moins un avis GHSA | Stratégies | Répétitions de référence |
|:---:|:---:|:---:|:---:|:---:|
| **68 262** | **151 597** | **3 764** | **4** | **500** (graine 42) |

## Sommaire

[Contexte](#contexte-académique) · [Questions de recherche](#questions-de-recherche) · [Fonctionnalités](#fonctionnalités) · [Architecture](#architecture) · [Données](#données) · [Infrastructure Big Data](#infrastructure-big-data) · [Méthodes](#méthodes) · [Résultats](#résultats) · [Interface](#interface) · [Installation](#installation) · [Limites](#limites) · [Équipe](#équipe)

---

## Contexte académique

| | |
|---|---|
| **Module** | Big Data |
| **Niveau** | Bachelor SD, Semestre 5, 2026-2027 |
| **Encadrant** | Pr. Mohamed Boussakssou |
| **Établissement** | École Supérieure de Technologie |
| **Période** | Octobre 2026 → Janvier 2027 |

Un logiciel dépend de bibliothèques, qui dépendent elles-mêmes d'autres bibliothèques. Une faille en amont peut donc toucher des projets qui ne la citent jamais. Comme on ne peut pas tout auditer, il faut choisir **par où commencer**.

<p align="center"><img src="docs/images/readme/propagation.svg" alt="Une compromission remonte vers les dépendants" width="100%"></p>

## Questions de recherche

- **RQ1.** Avec un budget d'audit limité, quels paquets auditer pour protéger le plus l'écosystème ?
- **RQ2.** Comment un correctif de sécurité se diffuse-t-il dans le graphe ?

| Hypothèse | État au vu des résultats |
|---|---|
| **H1.** La stratégie « risque pondéré » protège plus que les trois autres. | **Non confirmée** : les intervalles des stratégies informées se chevauchent. |
| **H2.** Les gains sont à rendements décroissants. | **Pas de conclusion** : non testée formellement. |
| **H3.** La diffusion d'un correctif présente une longue traîne. | **Observée dans le modèle** sur `@types/node`, avec un critère (p90 ≥ 2 × médiane) fixé après les résultats. |

## Fonctionnalités

| Élément | État | Précision |
|---|---|---|
| Préparation des données en 3 tables Parquet | ✅ Implémenté | extraction BigQuery manuelle |
| Graphe, degrés et PageRank | ✅ Implémenté | |
| Cascade Monte Carlo et 4 stratégies d'audit | ✅ Implémenté | |
| Diffusion des correctifs | ✅ Implémenté | modèle à probabilité constante |
| Isolation Forest | ✅ Implémenté | en ligne de commande, **non relié à l'API ni à l'interface** |
| API FastAPI et interface web à 6 vues | 🟡 Partiel | données d'exemple sans les Parquet, voir [Interface](#interface) |
| Import Neo4j | 🟡 Script séparé | l'application n'interroge pas Neo4j |
| Profilage PySpark | 🟡 Script séparé | `local[*]`, sur fichiers locaux |
| HDFS | ⚪ Hors `develop` | préparé en local, voir [Infrastructure](#infrastructure-big-data) |
| Modules `ingestion` et `processing` (`python -m`) | ⚪ Non implémenté | |
| Score de sécurité par projet | ⚪ Non collecté | terme constant dans le score de risque |
| Validation sur incidents historiques | ⚪ Non réalisée | envisagée : `event-stream`, `left-pad` |

## Architecture

<p align="center"><img src="docs/images/readme/architecture.svg" alt="Architecture de la version develop" width="100%"></p>

| Dossier | Rôle | Technologies |
|---|---|---|
| `src/blastradius/processing/` | nettoyage, Parquet, profilage | Polars, PySpark |
| `src/blastradius/graph/` | chargement, métriques, import Neo4j | NumPy, igraph, Neo4j |
| `src/blastradius/simulation/`, `strategies/` | cascade, correctifs, comparaison | NumPy, NetworkX |
| `src/blastradius/ml/` | détection d'anomalies | scikit-learn |
| `src/blastradius/api/` | routes et sources de données | FastAPI |
| `frontend/` | visualisations | Vite, JavaScript, Sigma.js, Graphology |

## Données

<p align="center"><img src="docs/images/readme/pipeline-donnees.svg" alt="Pipeline de données" width="100%"></p>

| Source | Utilisation |
|---|---|
| [deps.dev](https://deps.dev) via BigQuery, `NPMRequirements` | dépendances npm (échantillon `TABLESAMPLE`) |
| [deps.dev](https://deps.dev) via BigQuery, `AdvisoriesLatest` | avis **GHSA** npm (les avis `MAL` sont exclus) |

```mermaid
erDiagram
  PACKAGES ||--o{ EDGES : "source_id / target_id"
  PACKAGES ||--o{ VULNERABILITIES : package_id
  PACKAGES { string package_id  string ecosystem  string name }
  EDGES { string source_id  string target_id  string ecosystem }
  VULNERABILITIES { string package_id  string advisory_id  string advisory_type  string severity  float cvss3_score  datetime disclosed }
```

`source_id → target_id` signifie que **la source dépend de la cible**. Une compromission de la cible remonte vers la source. Détails : [data/SCHEMA.md](data/SCHEMA.md). Les données brutes et les Parquet ne sont pas versionnés.

> **Lecture des chiffres.** 23 130 des 68 262 identifiants contiennent `>` (chemins de dépendances imbriquées). Ils sont comptés comme des nœuds du graphe, pas nécessairement comme des paquets publiés distincts. Les résultats portent sur le jeu nettoyé ; `data/README.md` décrit un état antérieur (68 270 et 151 617).

## Infrastructure Big Data

**Dans `develop`** : les données sont stockées en **Parquet** sur disque local, préparées avec **Polars**. Un script **PySpark** (`processing/profile_spark.py`) profile les données en mode `local[*]` ; PySpark et Java s'installent à part.

**Préparé en local, hors de `develop`** : un environnement **Hadoop HDFS** avec Docker, qui fait partie du travail du projet.

<p align="center"><img src="docs/images/readme/hdfs-local.svg" alt="Environnement HDFS local" width="100%"></p>

- un NameNode et deux DataNodes, avec une réplication de 2 (`core-site.xml`, `hdfs-site.xml`) ;
- chargement des trois fichiers Parquet ;
- relecture et validation avec PySpark en mode `local[2]`.

> Cette configuration **n'est pas encore disponible dans `develop`** : son intégration fera l'objet d'une Pull Request distincte. Il s'agit d'un environnement de développement sur une seule machine, pas d'un cluster Spark distribué.

## Méthodes

### PageRank

Un nœud est d'autant plus central que des nœuds eux-mêmes importants en dépendent. PageRank mesure une **position dans le graphe**, pas un danger.

<p align="center"><img src="docs/images/readme/graph-metrics.svg" alt="Dépendants directs des cinq nœuds au PageRank le plus élevé" width="100%"></p>

### Cascade Monte Carlo

<p align="center"><img src="docs/images/readme/monte-carlo.svg" alt="Déroulé d'un scénario Monte Carlo" width="100%"></p>

1. **Origine** : tirée avec un poids de 0,1, augmenté de 1 si le nœud a un avis GHSA.
2. **Audit** : les nœuds choisis sont immunisés et ne transmettent pas.
3. **Cascade** : chaque nœud compromis atteint chaque dépendant avec la probabilité `p`.
4. **Protection** : `1 − compromis avec audit / compromis sans audit`, avec un intervalle à 95 % par bootstrap.

### Stratégies d'audit

| Stratégie | Critère de choix |
|---|---|
| Risque pondéré | `0,5 · rang PageRank + 0,3 · vulnérable + 0,2 · (1 − sécurité)` |
| Centralité | PageRank |
| Popularité | dépendants directs avec un bruit aléatoire (approximation, pas des téléchargements) |
| Aléatoire | tirage au hasard |

La sécurité est fixée à 0,5 faute de données : ce terme ne change aucun classement.

### Diffusion des correctifs

<p align="center"><img src="docs/images/readme/correctif.svg" alt="Adoption d'un correctif pas à pas" width="100%"></p>

Un dépendant devient éligible quand l'une de ses dépendances a adopté le correctif. Il l'adopte ensuite à chaque pas avec la probabilité `q`.

### Isolation Forest

<p align="center"><img src="docs/images/readme/isolation-forest.svg" alt="Principe d'Isolation Forest" width="100%"></p>

Le module repère les profils structurels inhabituels à partir de `dependents_direct`, `dependencies_direct` et `pagerank` (200 arbres, `contamination=0.05`, `random_state=42`). **Un profil inhabituel n'est pas une vulnérabilité**, et sans étiquettes l'exactitude n'est pas mesurée. Détails : [docs/ML_ANOMALY_DETECTION.md](docs/ML_ANOMALY_DETECTION.md).

## Résultats

Protocole : `p = 0,35`, 500 répétitions, graine 42. Source : dossier `results/`.

**Deux mesures différentes** : la protection **en aval** exclut le nœud d'origine (métrique principale) ; la protection **totale** le compte.

Budget d'audit de 5 % :

| Stratégie | En aval, formule du projet | En aval, sensibilité α = 0,9 [IC 95 %] | Totale [IC 95 %] |
|---|---:|---:|---:|
| Risque pondéré | 81,0 % | 85,1 % [67,6 ; 92,6] | 44,0 % [29,9 ; 55,9] |
| Centralité | 83,7 % | 83,7 % [64,6 ; 91,9] | 33,1 % [16,3 ; 47,6] |
| Popularité | 87,2 % | 87,2 % [71,6 ; 93,5] | 34,6 % [18,3 ; 48,9] |
| Aléatoire | 6,6 % | 6,6 % [2,8 ; 13,4] | 5,2 % [3,2 ; 7,6] |

- **Aucune stratégie informée n'est démontrée meilleure** qu'une autre.
- Toutes trois font nettement mieux que le choix aléatoire.
- Le total plus élevé du risque pondéré vient en partie de ce qu'il audite plus souvent l'origine (22,6 % des cas, contre environ 4 %).
- La variante α = 0,9 est une analyse de sensibilité, non adoptée ([décisions](docs/DECISIONS_SIMULATION.md)).

<p align="center"><img src="docs/images/readme/simulation-results.svg" alt="Protection en aval à 1 % et 5 % de budget" width="100%"></p>
<p align="center"><img src="docs/images/readme/audit-strategies.svg" alt="Protection totale selon le budget" width="100%"></p>

**Correctif sur `@types/node`** (1 638 dépendants) : le délai médian est de 8, 3 et 2 pas pour `q` = 0,1, 0,3 et 0,5. Un pas n'est pas un jour.

<p align="center"><img src="docs/images/readme/patch-delays.svg" alt="Délais de diffusion d'un correctif" width="100%"></p>

## Interface

Six vues : Control Center, Graph Explorer, Risques, Simulation, Strategy et Correctifs.

<p align="center"><img src="docs/images/readme/graph-explorer.png" alt="Graph Explorer" width="100%"></p>
<p align="center"><i>Graph Explorer : sous-graphe publié dans <code>results/graph.json</code> (133 nœuds, 224 relations). La couleur suit un indice de centralité, pas une probabilité de faille.</i></p>

<p align="center"><img src="docs/images/readme/globe.png" alt="Globe des dépendances" width="420"></p>
<p align="center"><i>Globe du Control Center : le même sous-graphe en trois dimensions.</i></p>

### D'où viennent les données affichées

<p align="center"><img src="docs/images/readme/flux-api.svg" alt="Sources des réponses de l'API" width="100%"></p>

> ⚠️ **Sans les fichiers Parquet, une partie de l'interface affiche des données d'exemple fictives sans le signaler** (classement des risques, comparaison, simulation, fiches, correctif par défaut). Pour des chiffres fiables, utilisez les [résultats](#résultats) ci-dessus ou lancez l'API avec `BLASTRADIUS_DATA`.

## Installation

Prérequis : Python 3.11+, Node.js 18+. Docker uniquement pour Neo4j.

```bash
git clone https://github.com/Chaymae-El-Bahloul/BlastRadius-Plus.git
cd BlastRadius-Plus              # branche par défaut : develop
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**API** (à la racine) :

```bash
PYTHONPATH=src uvicorn blastradius.api.main:app --port 8001
# avec vos Parquet :
PYTHONPATH=src BLASTRADIUS_DATA=data/processed_v2 uvicorn blastradius.api.main:app --port 8001
```

Sous PowerShell, définissez d'abord `$env:PYTHONPATH="src"` et `$env:BLASTRADIUS_DATA="data/processed_v2"`. Documentation interactive : `http://localhost:8001/docs`.

**Interface** (second terminal) :

```bash
cd frontend
npm ci
npm run dev
```

### Reproduire les analyses

1. Exécutez [les requêtes SQL](scripts/extract_queries.sql) dans BigQuery et enregistrez `data/raw/edges_sample.csv` et `data/raw/vulns_npm.csv`.
2. Lancez :

```bash
export PYTHONPATH=src
python src/blastradius/processing/make_dev_sample.py      # écrit dans data/processed/
python scripts/run_anomaly_detection.py                   # lit data/processed/
python -m blastradius.simulation.real_comparison --data data/processed --runs 500 --p 0.35 --out results/mon_essai.json
```

La préparation écrit dans `data/processed/`, tandis que l'API et plusieurs scripts lisent par défaut `data/processed_v2/` : indiquez le dossier voulu. Un nouvel échantillon BigQuery ne redonnera pas exactement les mêmes chiffres.

### Neo4j (facultatif)

Prérequis : `packages.parquet` et `edges.parquet` dans `data/processed/`.

```bash
cp .env.example .env             # choisissez un mot de passe
docker compose up -d neo4j
export NEO4J_PASSWORD=...        # le script ne lit pas .env
python src/blastradius/graph/import_neo4j.py
```

`A -[:DEPENDS_ON]-> B` signifie « A dépend de B ». Le script n'efface pas les anciennes données : utilisez une base vide.

### Tests

```bash
PYTHONPATH=src pytest --ignore=tests/api/test_contracts.py   # 44 réussis (commit 3183d29)
# tests de contrat, avec l'API lancée :
BASE_URL=http://127.0.0.1:8001 pytest tests/api/test_contracts.py
```

## Limites

- Échantillon partiel et non connexe, fortement marqué par les paquets AWS et Smithy.
- `p` et `q` sont des hypothèses, pas des mesures.
- Popularité approchée, avis GHSA seulement, aucun score de sécurité.
- Données d'exemple non signalées dans l'interface sans les Parquet.
- Les libellés de l'interface ne reflètent pas tous les résultats de ce document.

## Équipe

<p align="center"><img src="docs/images/readme/team.svg" alt="Contributions de l'équipe" width="100%"></p>

| Membre | Domaines | Réalisations | Relit le code de |
|---|---|---|---|
| **Khadija El Basri** | Data Engineering · Big Data · Machine Learning | extraction SQL, préparation et qualité des données, Polars, Parquet, PySpark ; HDFS en local ; Isolation Forest | Chaymae |
| **Samah Boudallaa** | Graph Intelligence | graphe et Neo4j, métriques, propagation, stratégies, correctifs, simulations | Khadija |
| **Chaymae El Bahloul** | Backend et interface | API FastAPI, interface web, visualisations, intégration | Samah |

Organisation : branches `feature/*`, intégration dans `develop` par Pull Request. Voir [la structure Git](docs/GIT_STRUCTURE.md) et [le plan de tâches](docs/TASKS.md).

## Références et licence

[deps.dev](https://deps.dev) · [GitHub Advisories](https://github.com/advisories) · [Neo4j](https://neo4j.com)

Projet sous licence [MIT](LICENSE). Les données restent soumises aux conditions de leurs sources.
