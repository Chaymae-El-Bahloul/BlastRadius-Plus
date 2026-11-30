# Données

Ce dossier contient les fichiers bruts utilisés pour construire l'échantillon de développement et les tables Parquet produites par le script de préparation. Les fichiers de `data/raw/` et `data/processed/` sont ignorés par Git ; seuls les fichiers `.gitkeep` sont versionnés.

## Sources utilisées

| Source | Données utilisées | Extraction |
|---|---|---|
| [deps.dev](https://deps.dev) | Dépendances npm | Dataset BigQuery public `bigquery-public-data.deps_dev_v1`, table `NPMRequirements` |
| [deps.dev](https://deps.dev) | Avis de sécurité GHSA associés aux paquets npm | Dataset BigQuery public `bigquery-public-data.deps_dev_v1`, table `AdvisoriesLatest` |

La requête sur les avis filtre les identifiants `GHSA-*`. Les avis de type malware (`MAL`) ne sont donc pas inclus. OpenSSF Scorecard n'est pas encore collecté. Les conditions d'utilisation des données restent celles de leurs sources ; consultez-les avant toute réutilisation.

## Reconstruire les tables

Depuis la racine du dépôt :

1. Préparez l'accès à BigQuery et exécutez les requêtes de [`scripts/extract_queries.sql`](../scripts/extract_queries.sql). La première requête utilise `TABLESAMPLE SYSTEM (0.1 PERCENT)` : elle produit un échantillon, pas le graphe complet.
2. Exportez les résultats CSV sous les noms `data/raw/edges_sample.csv` et `data/raw/vulns_npm.csv`.
3. Installez les dépendances Python du projet si nécessaire (`pip install -r requirements.txt`).
4. Lancez `python src/blastradius/processing/make_dev_sample.py`. Le script écrit `packages.parquet`, `edges.parquet` et `vulnerabilities.parquet` dans `data/processed/`.

Le sandbox BigQuery peut permettre d'interroger le dataset public sans configurer de facturation, mais ses quotas et limites s'appliquent. Vérifiez les conditions et limites courantes de Google Cloud avant l'extraction.

## Échantillon présent dans le dépôt de travail

Comptages vérifiés dans les fichiers locaux, pour l'extraction du 30 novembre 2026 :

| Table | Fichier brut | Lignes brutes | Fichier Parquet | Lignes préparées |
|---|---|---:|---|---:|
| Dépendances | `edges_sample.csv` | 151 698 | `edges.parquet` | 151 617 |
| Avis GHSA npm | `vulns_npm.csv` | 8 502 | `vulnerabilities.parquet` | 8 502 |
| Paquets | — | — | `packages.parquet` | 68 270 |

Le nombre d'arêtes préparées diffère du nombre de lignes CSV car le script élimine les lignes incomplètes, les auto-dépendances et les doublons. Les fichiers bruts et Parquet étant ignorés par Git, ces comptages décrivent l'échantillon présent localement et ne sont pas garantis par un clone seul.

## Limites connues

- Le graphe est partiel : la requête échantillonne `NPMRequirements`. Les métriques calculées sur ces arêtes, notamment les nombres de dépendants, peuvent être sous-estimées.
- Les avis extraits sont limités aux GHSA npm ; les avis `MAL` et les données Scorecard ne sont pas inclus.
- Une extraction complète et un échantillon final représentatif restent à réaliser.
