# Data

Raw data is never versioned. This file explains how to rebuild it.

## Sources
| Source | Content | Access |
|---|---|---|
| deps.dev | npm dependency graph, versions, dates | BigQuery public dataset `bigquery-public-data.deps_dev_v1` |
| OSV.dev | vulnerabilities per package | JSON dump for npm (`gs://osv-vulnerabilities/npm/all.zip`) |
| OpenSSF Scorecard | security score per project (0-10) | public BigQuery dataset or deps.dev project data |

## Steps
1. Create a free Google Cloud account, enable BigQuery.
2. Run the extraction query (saved in `scripts/`), export the sample to `data/raw/`.
3. Download and unzip the OSV npm dump into `data/raw/osv/`.
4. Run `python -m blastradius.processing` to produce Parquet files in `data/processed/`.

## Sample
- Extraction date: TODO
- Sample size (rows per table): TODO