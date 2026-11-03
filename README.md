# BlastRadius+

> **Protéger l'écosystème open source, avec moins d'efforts et plus d'impact.**

BlastRadius+ est un projet Big Data qui modélise l'écosystème des dépendances logicielles (npm, PyPI, Maven) sous forme de graphe, puis simule la propagation d'une vulnérabilité afin de comparer des stratégies d'audit.

**Projet académique** : module *Big Data*, Semestre 5 (S5) du Bachelor, année universitaire 2026-2027.

> Statut : version initiale. La structure et la documentation sont en place, l'implémentation est en cours.

---

## Contexte académique

| | |
|---|---|
| **Module** | Big Data |
| **Niveau** | Bachelor SD, Semestre 5 |
| **Encadrant** | Pr. Mohamed Boussakssou |
| **Établissement** | Ecole Superieure de Technologie |
| **Période** | Octobre 2026 → Janvier 2027 |

## Question de recherche

1. Si l'on devait auditer seulement **100 paquets** sur des millions, lesquels protégeraient le plus l'écosystème logiciel ?
2. À quelle vitesse un correctif de sécurité se propage-t-il réellement dans le graphe ?

## Objectif

Comparer différentes stratégies de protection à **budget d'audit égal** et mesurer leur efficacité à partir d'un graphe de dépendances réel.

Stratégies comparées :

| Stratégie | Principe |
|---|---|
| Centralité | Auditer les paquets les plus centraux du graphe |
| Popularité | Auditer les paquets les plus téléchargés / utilisés |
| Risque pondéré | Combiner centralité, vulnérabilités connues et score de sécurité |
| Aléatoire | Référence (baseline) |

---

## Architecture

```
Sources de données  →  Préparation & Stockage  →  Graphe de dépendances  →  Analyse & Simulation  →  Visualisation & API
npm / PyPI / Maven      Parquet + Polars            Neo4j (Cypher)            NetworkX / igraph         Sigma.js / Cosmograph
OSV / OpenSSF                                                                                          FastAPI
```

1. **Sources** : dépendances (paquets, versions), vulnérabilités (OSV), scores de sécurité (OpenSSF Scorecard).
2. **Préparation** : nettoyage, transformation, stockage au format Parquet.
3. **Graphe** : modélisation dans Neo4j, métriques (centralité, communautés), requêtes Cypher.
4. **Simulation** : modèles de cascade, comparaison des stratégies, mesure de l'impact.
5. **Visualisation** : exploration interactive, animation de la propagation, interface web via FastAPI.

## Validation sur incidents historiques

Nous vérifions si notre classement de risque (calculé *avant* l'incident) aurait identifié les paquets concernés :

- `event-stream`
- `left-pad`
- `Log4Shell` (log4j)
- `xz`

> Les résultats chiffrés seront ajoutés ici après les simulations.

---

## Stack technique

- **Langage** : Python 3.11+
- **Données** : Polars, Parquet
- **Base de graphe** : Neo4j
- **Analyse** : NetworkX, igraph
- **API** : FastAPI
- **Frontend** : Sigma.js / Cosmograph
- **Infra** : Docker Compose

## Structure du dépôt

```
blastradius-plus/
├── data/
│   ├── raw/              # données brutes (non versionnées)
│   └── processed/        # fichiers Parquet (non versionnés)
├── src/blastradius/
│   ├── ingestion/        # collecte npm / PyPI / Maven / OSV / OpenSSF
│   ├── processing/       # nettoyage + conversion Parquet
│   ├── graph/            # chargement Neo4j + requêtes Cypher
│   ├── simulation/       # modèles de cascade
│   ├── strategies/       # stratégies d'audit
│   └── api/              # FastAPI
├── frontend/             # visualisation interactive
├── notebooks/            # exploration et analyses
├── tests/
├── docs/                 # architecture, rapport, images
└── scripts/              # scripts utilitaires
```

---

## Installation

### Prérequis

- Python 3.11+
- Docker et Docker Compose
- Node.js 18+ (pour le frontend)

### Démarrage

```bash
git clone https://github.com/<username>/blastradius-plus.git
cd blastradius-plus

# Environnement Python
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt

# Neo4j
docker compose up -d neo4j

# Pipeline de données
python -m blastradius.ingestion
python -m blastradius.processing
python -m blastradius.graph

# API
uvicorn blastradius.api.main:app --reload
```

> Les données ne sont pas versionnées (trop volumineuses). Voir [`data/README.md`](data/README.md) pour les télécharger.

---

## Planning

- **Durée** : octobre 2026 → janvier 2027 (3 mois)
- **Équipe** : 3 étudiants (données, algorithmes, visualisation)
- **Matériel** : 3 ordinateurs standards + connexion internet

## Organisation Git

- `main` : version stable
- `develop` : intégration
- `feature/<nom>` : une branche par fonctionnalité (`feature/ingestion`, `feature/graph`, `feature/frontend`...)
- Toute modification passe par une Pull Request relue par un autre membre.

Convention de commits : `feat:`, `fix:`, `docs:`, `chore:`, `refactor:`

## Équipe

| Nom | Rôle |
|---|---|
| Khadija El Basri | Données & ingestion |
| Samah Boudallaa | Graphe, algorithmes & simulation |
| Chaymae El Bahloul | Visualisation & API |

## Licence

Projet distribué sous licence MIT. Voir [`LICENSE`](LICENSE).

Les données collectées (npm, PyPI, Maven, OSV, OpenSSF Scorecard) restent soumises aux licences et conditions d'utilisation de leurs sources respectives.

---

**Moins de paquets à auditer = plus de sécurité pour tous.**
