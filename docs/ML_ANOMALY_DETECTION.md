# Structural Anomaly Detection

## Objective

BlastRadius+ uses Isolation Forest to identify packages with unusual
structural profiles in the dependency graph.

This module provides an unsupervised machine learning approach based
on graph metrics.

## Input features

- `dependents_direct`: number of direct dependents.
- `dependencies_direct`: number of direct dependencies.
- `pagerank`: graph centrality score.

## Data prerequisites

Before running the model, the following processed Parquet files must
be available in `data/processed/`:

- `packages.parquet`
- `edges.parquet`
- `vulnerabilities.parquet`

These files are produced by the project's data preparation pipeline.
They are not included in this ML contribution.

The ML script does not perform raw data extraction or preprocessing.

## Method

Graph metrics are calculated from the processed Parquet dataset.
Isolation Forest assigns an anomaly score to each package.

A higher `anomaly_score` indicates a more unusual structural profile.
The `is_anomaly` column identifies packages classified as anomalies.

The default contamination parameter is 0.05 (5%). It is a model
configuration, not an observed vulnerability rate.

## Run

From the repository root, after preparing the required data files:

    PYTHONPATH=src python scripts/run_anomaly_detection.py

Optional parameters:

    --data-dir data/processed
    --output results/anomaly_scores.parquet
    --contamination 0.05
    --random-state 42

The output contains `package_id`, `anomaly_score`, and `is_anomaly`.

Generated results are not committed to the repository.

## Limitations

- Structural anomalies are not confirmed vulnerabilities.
- The anomaly score is not a vulnerability probability.
- Results depend on the graph snapshot and its coverage.
- Contamination controls the proportion of anomalies identified by
  the model.
- The model uses graph metrics, not vulnerability labels as training
  targets.

Results must be interpreted as a structural anomaly ranking, not as
a security verdict.
