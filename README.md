<p align="center"><img src="docs/images/banner.svg" alt="BlastRadius+ : analyse du risque de propagation dans les dépendances npm" width="100%"></p>

<p align="center"><b>Understand dependency risk. Reveal critical paths. Prioritize security.</b></p>

<p align="center">
<img alt="Python" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
<img alt="Données" src="https://img.shields.io/badge/Donn%C3%A9es-Polars%20%7C%20Parquet-CD792C">
<img alt="ML" src="https://img.shields.io/badge/ML-scikit--learn-F7931E">
<img alt="API" src="https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white">
<img alt="Interface" src="https://img.shields.io/badge/Interface-Vite%20%7C%20Sigma.js-8B5CF6">
<img alt="Licence" src="https://img.shields.io/badge/Licence-MIT-green">
</p>

BlastRadius+ modélise un **échantillon** de dépendances npm sous forme de graphe, simule la propagation d'une compromission et la diffusion d'un correctif, puis compare quatre façons de choisir quoi auditer en premier à budget égal.

Projet académique, module Big Data (S5, 2026-2027), École Supérieure de Technologie, encadré par le Pr. Mohamed Boussakssou. Ce n'est pas un scanner de vulnérabilités.

| Nœuds du graphe | Relations de dépendance | Nœuds avec au moins un avis GHSA | Stratégies | Répétitions |
|:---:|:---:|:---:|:---:|:---:|
| **68 262** | **151 597** | **3 764** | **4** | **500** (graine 42) |

**Sommaire** : [Problème](#le-problème) · [Aperçu](#aperçu) · [Fonctionnalités](#fonctionnalités) · [Responsive](#interface-responsive) · [Architecture](#architecture) · [Données](#données) · [Algorithmes](#algorithmes) · [Résultats](#résultats-de-référence) · [Installation](#installation) · [API](#api) · [Tests](#tests) · [Limites](#limites) · [Équipe](#équipe)

## Le problème

Un paquet en utilise d'autres, qui en utilisent d'autres. Une faille en amont peut donc toucher des projets qui ne la citent jamais directement. On ne peut pas tout auditer : **par où commencer ?**

- **Question 1.** À budget d'audit égal, quelle stratégie limite le plus la propagation ?
- **Question 2.** À quelle vitesse un correctif peut-il se diffuser dans le graphe ?

<img src="docs/images/animations/dependency-propagation.svg" alt="Une compromission remonte vers les dépendants" width="100%">

## Aperçu

<img src="docs/images/interface/hero.png" alt="Accueil de l'application" width="100%">

Le réseau animé de l'accueil est une **illustration**. Les quatre chiffres viennent des résultats de référence.

<img src="docs/images/interface/control-center.png" alt="Control Center" width="100%">

| Globe (sous l'accueil) | Simulation Studio (mode démonstration, données fictives) |
|---|---|
| <img src="docs/images/interface/globe.png" alt="Globe"> | <img src="docs/images/interface/simulation-demo.png" alt="Simulation en mode démonstration"> |

Les captures « Accueil », « Control Center » et « Globe » ont été prises sans les Parquet (mode « résultats seuls »).

## Fonctionnalités

Les six espaces de l'interface :

| Espace | Contenu | Sans les Parquet |
|---|---|---|
| Control Center | indicateurs, résultats de référence, avis, aperçus | ✅ fichiers de `results/` |
| Graph Explorer | sous-graphe interactif et fiche d'un nœud | ✅ sous-graphe publié |
| Centralité | classement PageRank et avis connus | ⚪ indisponible |
| Simulation | cascade avec ou sans audit | ⚪ indisponible |
| Strategy | résultats de référence, comparaison en direct | ✅ références seules |
| Correctifs | diffusion d'un correctif depuis un nœud | ✅ résultats publiés (`@types/node`) |

L'application indique toujours sa source de données :

| Mode | Activation | Comportement |
|---|---|---|
| **Réel** | `BLASTRADIUS_DATA=<dossier>` | calculs sur vos Parquet |
| **Résultats seuls** | aucune variable | fichiers officiels de `results/` ; le reste répond `503` |
| **Démonstration** | `BLASTRADIUS_DEMO=1` (API) ou `VITE_DEMO=1` (interface) | données **fictives**, signalées à l'écran |

Aucune donnée fictive n'est servie hors du mode démonstration.

### État du projet

| Élément | État | Remarque |
|---|---|---|
| Préparation Polars, 3 tables Parquet | ✅ implémenté | extraction BigQuery manuelle |
| Métriques, cascade, 4 stratégies, correctifs | ✅ implémenté et testé | `tests/graph`, `tests/simulation` |
| API FastAPI et 6 espaces web | ✅ implémenté | |
| Isolation Forest | ✅ implémenté et testé | script en ligne de commande, **non relié à l'API ni à l'interface** |
| Import Neo4j | 🟡 script et test | l'application n'en dépend pas |
| PySpark | 🟡 script de profilage local | `local[*]`, sur des fichiers locaux |
| HDFS | 🟡 réalisé en local | 1 NameNode, 2 DataNodes sur une seule machine, voir [Stockage](#stockage-et-calcul) |
| Modules `ingestion` et `processing` (`python -m`) | 🔴 à implémenter | |
| Score de sécurité par projet | 🔴 non collecté | terme constant à 0,5 |
| Validation sur incidents historiques | 🔴 non réalisée | |

## Interface responsive

L'interface web s'adapte aux écrans d'ordinateur et de mobile : mise en page en colonne, navigation par onglets défilants, Hero simplifié sur petit écran, réduction des animations (`prefers-reduced-motion`) et pause hors écran. Les vérifications ont été faites dans un **viewport mobile émulé** (390 px), pas sur un téléphone physique. Il n'existe pas d'application mobile native.

## Architecture

<img src="docs/images/architecture/architecture-overview.svg" alt="Architecture" width="100%">

| Composant | Entrée → sortie | Technologie |
|---|---|---|
| `processing/make_dev_sample.py` | CSV → Parquet | Polars |
| `graph/loader.py` | Parquet → objet `Ecosystem` | NumPy, Polars |
| `graph/metrics.py` | `Ecosystem` → degrés, PageRank | igraph |
| `simulation/`, `strategies/` | `Ecosystem` → protection, délais | NumPy, NetworkX |
| `ml/` | métriques → score d'anomalie | scikit-learn |
| `api/` | Parquet ou `results/` → JSON | FastAPI |
| `frontend/` | JSON → vues | Vite, Sigma.js, Graphology |
| `graph/import_neo4j.py` | Parquet → nœuds et relations | Neo4j 5 |

<img src="docs/images/architecture/application-flow.svg" alt="Flux applicatif" width="100%">

### Stockage et calcul

L'application lit des fichiers **Parquet sur le disque local** ; elle ne dépend pas de HDFS pour fonctionner.

En complément, un environnement **Hadoop HDFS** a été monté **en local** avec Docker (réalisé par Khadija El Basri avec accompagnement technique) :

- un NameNode et deux DataNodes, configurés par `core-site.xml` et `hdfs-site.xml` ;
- chargement des trois fichiers Parquet, puis vérification de l'état du stockage ;
- relecture et validation des trois fichiers avec **PySpark en mode `local[2]`**.

La configuration HDFS et le script de démarrage local sont versionnés avec le projet. C'est un environnement de développement sur une seule machine : ni cluster Spark distribué, ni mise en production.

Le script `src/blastradius/processing/profile_spark.py` est distinct : il profile les Parquet de `data/processed/` en mode `local[*]` (PySpark et Java à installer à part).

## Données

<img src="docs/images/architecture/data-pipeline.svg" alt="Pipeline de données" width="100%">

| Source | Utilisation |
|---|---|
| deps.dev via BigQuery, `NPMRequirements` | dépendances (échantillon `TABLESAMPLE`) |
| deps.dev via BigQuery, `AdvisoriesLatest` | avis **GHSA** npm |

```mermaid
erDiagram
  PACKAGES ||--o{ EDGES : "source_id / target_id"
  PACKAGES ||--o{ VULNERABILITIES : package_id
  PACKAGES { string package_id  string ecosystem  string name }
  EDGES { string source_id  string target_id  string ecosystem }
  VULNERABILITIES { string package_id  string advisory_id  string advisory_type  string severity  float cvss3_score  datetime disclosed }
```

`source_id → target_id` signifie **source dépend de target**. Une compromission de `target` remonte vers `source`. Détails : [data/SCHEMA.md](data/SCHEMA.md). Les Parquet ne sont pas versionnés.

> **Lecture des identifiants.** Un nœud n'est pas forcément un paquet publié distinct. 23 130 des 68 262 identifiants contiennent `>` (par exemple `npm:electron-usb>0.0.11>node-pre-gyp>nopt`), une notation qui décrit vraisemblablement une dépendance embarquée dans un paquet. Ils sont valides dans le graphe, n'y ont aucun dépendant, et sont à l'origine de 80 773 des 151 597 relations. C'est pourquoi on parle ici de **nœuds du graphe**.

## Algorithmes

### Graphe et PageRank

<img src="docs/images/concepts/dependency-network.svg" alt="Exemple de graphe" width="100%">

**PageRank** donne plus de poids à un nœud dont dépendent des nœuds eux-mêmes importants. Il mesure une position dans le graphe, pas un danger.

<img src="docs/images/analytics/graph-metrics.svg" alt="Nœuds les plus centraux" width="100%">

### Monte Carlo et stratégies d'audit

<img src="docs/images/concepts/monte-carlo.svg" alt="Scénario Monte Carlo" width="100%">

1. **Origine** : tirée avec un poids 0,1, plus 1 si le nœud a un avis GHSA.
2. **Audit** : `budget × nombre de nœuds` nœuds sont immunisés.
3. **Cascade** : chaque nœud compromis atteint chaque dépendant avec la probabilité `p`.
4. **Protection** : `1 − compromis avec audit / compromis sans audit`, intervalle à 95 % par bootstrap.

| Stratégie | Classement |
|---|---|
| Risque pondéré | `0,5·rang(PageRank) + 0,3·vulnérable + 0,2·(1 − 0,5)` |
| Centralité | PageRank |
| Popularité | dépendants directs × bruit log-normal (approximation, pas des téléchargements) |
| Aléatoire | tirage sans remise |

### Diffusion des correctifs

<img src="docs/images/animations/patch-diffusion.svg" alt="Adoption d'un correctif" width="100%">

Un dépendant devient éligible quand une de ses dépendances a adopté le correctif, puis l'adopte à chaque pas avec la probabilité `q`.

### Isolation Forest (détection d'anomalies)

<img src="docs/images/concepts/isolation-forest.svg" alt="Principe d'Isolation Forest" width="100%">

Variables : `dependents_direct`, `dependencies_direct`, `pagerank`. Réglages : 200 arbres, `contamination=0.05`, `random_state=42`. Sur les métriques publiées, **3 414** nœuds sont signalés (part fixée par la contamination), avec en tête `@smithy/core`, `@smithy/property-provider` et `@aws-sdk/types`. **Un profil inhabituel n'est pas une vulnérabilité** ; sans étiquettes, l'exactitude n'est pas mesurée. Détails : [docs/ML_ANOMALY_DETECTION.md](docs/ML_ANOMALY_DETECTION.md).

## Résultats de référence

Budget d'audit de 5 %, `p = 0,35`, 500 répétitions, graine 42. Deux mesures à ne pas confondre :

- **en aval** : le nœud d'origine est exclu (mesure principale) ;
- **totale** : le nœud d'origine est compris.

| Stratégie | En aval, formule du projet | En aval, sensibilité α = 0,9 [IC 95 %] | Totale [IC 95 %] |
|---|---:|---:|---:|
| Risque pondéré | 81,0 % | 85,1 % [67,6 ; 92,6] | 44,0 % [29,9 ; 55,9] |
| Centralité | 83,7 % | 83,7 % [64,6 ; 91,9] | 33,1 % [16,3 ; 47,6] |
| Popularité | 87,2 % | 87,2 % [71,6 ; 93,5] | 34,6 % [18,3 ; 48,9] |
| Aléatoire | 6,6 % | 6,6 % [2,8 ; 13,4] | 5,2 % [3,2 ; 7,6] |

**Ce qu'on peut conclure :**

- En aval, les intervalles des trois stratégies informées se chevauchent : **aucune supériorité n'est démontrée**.
- Les trois font nettement mieux que le choix aléatoire.
- Le total plus élevé du risque pondéré vient en partie de ce qu'il audite plus souvent le nœud d'origine (22,6 % des cas, contre environ 4 %).
- La colonne « formule du projet » n'a pas d'intervalle publié. La variante α = 0,9 est une analyse de sensibilité, non adoptée ([décisions](docs/DECISIONS_SIMULATION.md)).

<img src="docs/images/analytics/simulation-results.svg" alt="Protection en aval selon le budget" width="100%">

<img src="docs/images/analytics/audit-strategies.svg" alt="Protection totale selon le budget" width="100%">

**Correctif sur `@types/node`** (1 638 dépendants) : délai médian de 8, 3 et 2 pas pour `q` = 0,1, 0,3 et 0,5 ; 90e percentile de 25, 7 et 4. Un pas n'est pas un jour.

<img src="docs/images/analytics/patch-delays.svg" alt="Délais de diffusion" width="100%">

## Installation

Prérequis : Python 3.11+, Node.js 18+. Docker seulement pour Neo4j.

```bash
git clone https://github.com/Chaymae-El-Bahloul/BlastRadius-Plus.git
cd BlastRadius-Plus              # branche par défaut : develop
python -m venv .venv
source .venv/bin/activate        # PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cd frontend && npm ci && cd ..
```

**Terminal 1, l'API** (à la racine) :

```bash
# résultats officiels seuls
PYTHONPATH=src uvicorn blastradius.api.main:app --port 8001
# ou calculs sur vos Parquet (voir « Dossiers de données »)
PYTHONPATH=src BLASTRADIUS_DATA=data/processed_v2 uvicorn blastradius.api.main:app --port 8001
```

PowerShell : `$env:PYTHONPATH="src"; $env:BLASTRADIUS_DATA="data/processed_v2"`, puis la commande `uvicorn`.

**Terminal 2, l'interface** : `cd frontend && npm run dev`.

**Démonstration sans API** : `cd frontend && VITE_DEMO=1 npm run dev` (PowerShell : `$env:VITE_DEMO="1"; npm run dev`).

### Dossiers de données

Aucun Parquet n'est versionné. Deux dossiers sont utilisés par le code :

| Dossier | Utilisé par |
|---|---|
| `data/processed/` | sortie de `make_dev_sample.py` ; anomalies, import Neo4j, profilage PySpark |
| `data/processed_v2/` | valeur par défaut des scripts de comparaison, de correctif, de réglage et d'export |

L'API n'utilise des données réelles que si `BLASTRADIUS_DATA` est défini. Les résultats de référence correspondent au jeu de 68 262 nœuds et 151 597 relations ; vérifiez le dossier choisi :

```bash
python -c "import polars as pl,sys; [print(f, pl.read_parquet(f'{sys.argv[1]}/{f}.parquet').height) for f in ('packages','edges')]" data/processed_v2
```

### Neo4j (facultatif)

Prérequis : `packages.parquet` et `edges.parquet` dans `data/processed/`, les paquets Python `neo4j` et `pyarrow`.

```bash
cp .env.example .env             # changez le mot de passe
docker compose up -d neo4j       # ports 7474 et 7687
export NEO4J_PASSWORD=...        # le script Python ne lit pas .env
python src/blastradius/graph/import_neo4j.py
```

`A -[:DEPENDS_ON]-> B` signifie « A dépend de B ». Requêtes de contrôle : `src/blastradius/graph/validation.cypher`. Le script n'efface pas les anciennes données : utilisez une base vide.

### Reproduire les analyses

1. Exécutez [les requêtes](scripts/extract_queries.sql) dans BigQuery et enregistrez `data/raw/edges_sample.csv` et `data/raw/vulns_npm.csv`.
2. Lancez, avec `PYTHONPATH=src` :

```bash
python src/blastradius/processing/make_dev_sample.py
python -c "from blastradius.graph.metrics import main; main('data/processed')"
python scripts/run_anomaly_detection.py
python -m blastradius.simulation.real_comparison --data data/processed --runs 500 --p 0.1 0.2 0.35 0.5 --out results/mon_essai.json
python -m blastradius.simulation.origin_check data/processed
```

`TABLESAMPLE` tire un échantillon différent à chaque extraction : les chiffres ne seront pas identiques. La graine fige la simulation, pas l'extraction.

## API

Documentation interactive : `http://localhost:8001/docs`. Les routes métier existent aussi sous le préfixe `/api`.

| Route | Rôle |
|---|---|
| `GET /health`, `GET /api/status` | état et mode de données |
| `GET /api/reference`, `GET /api/stats` | résultats de référence et totaux |
| `GET /graph`, `GET /vulnerabilities` | sous-graphe et avis |
| `GET /packages/{id}`, `GET /packages/{id}/dependents` | fiche et dépendants d'un nœud |
| `GET /top-risk`, `GET /api/top-risk/pagerank` | classements par PageRank |
| `POST /simulate`, `GET /strategies/compare` | simulations (protection en aval) |
| `GET /patch-diffusion` | diffusion d'un correctif |

Le champ `risk_score` de l'API vaut `PageRank / PageRank maximal`. Ce n'est **pas** la formule de la stratégie « risque pondéré ».

## Tests

```bash
PYTHONPATH=src pytest --ignore=tests/api/test_contracts.py
# contrats : API lancée sur des Parquet
BASE_URL=http://127.0.0.1:8001 pytest tests/api/test_contracts.py
# interface
cd frontend && npm run build
```

Dernière vérification (décembre 2026) : 50 tests hors contrats réussis et build réussi. Les 9 tests de contrat ont réussi sur des **Parquet synthétiques** ; ils restent à exécuter sur les données réelles.

## Structure du dépôt

```text
src/blastradius/  graph, simulation, strategies, ml, api, processing, ingestion
frontend/         interface Vite (accueil, globe, six espaces)
results/          résultats publiés
tests/            tests automatisés
scripts/          SQL, anomalies, génération des visuels
data/             schéma et notes ; données non versionnées
docs/             décisions, cahier des charges, images
```

## Limites

- Échantillon partiel, non connexe, fortement marqué par les paquets AWS et Smithy.
- Les nœuds à notation `>` sont comptés avec les autres ; leur effet sur les résultats n'est pas mesuré.
- `p` et `q` sont des hypothèses, pas des mesures.
- Popularité approchée ; avis GHSA seulement ; pas de score de sécurité par projet.
- Calculs sur une seule machine.

**Perspectives** : mesurer l'effet des nœuds embarqués, extraction complète, calcul distribué, dates de publication réelles.

## Équipe

<p align="center"><img src="docs/images/team.svg" alt="Contributions de l'équipe" width="100%"></p>

| Membre | Domaines | Réalisations |
|---|---|---|
| **Khadija El Basri** | Data Engineering · Big Data · Machine Learning | extraction SQL, préparation et qualité des données, Polars et Parquet ; Hadoop HDFS (Docker) et PySpark `local[2]`, en local ; module Isolation Forest, script, tests et documentation |
| **Samah Boudallaa** | Graph Intelligence | graphe et Neo4j, métriques, cascade et propagation, stratégies, diffusion des correctifs, réglages des simulations |
| **Chaymae El Bahloul** | Backend et interface | API FastAPI, interface web, tableau de bord, visualisations et intégration |

La source de données de l'API est un travail partagé (Samah et Chaymae). Organisation : branches `feature/*`, intégration dans `develop`, Pull Requests relues en rotation ([détails](docs/GIT_STRUCTURE.md)).

## Références et licence

[deps.dev](https://deps.dev) · [GitHub Advisories](https://github.com/advisories)

Licence [MIT](LICENSE). Les données restent soumises aux conditions de leurs sources.
