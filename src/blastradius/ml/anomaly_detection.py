"""Detection of structurally unusual packages using Isolation Forest."""

import numpy as np
import polars as pl
from sklearn.ensemble import IsolationForest

FEATURES = [
    "dependents_direct",
    "dependencies_direct",
    "pagerank",
]


def detect_anomalies(
    metrics: pl.DataFrame,
    contamination: float = 0.05,
    random_state: int = 42,
) -> pl.DataFrame:
    """Rank packages by structural anomaly score.

    A higher anomaly_score indicates a more unusual graph profile.
    This score does not represent vulnerability probability.
    """
    missing = [col for col in ["package_id", *FEATURES]
               if col not in metrics.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if metrics.height < 2:
        raise ValueError("At least two packages are required.")

    package_ids = metrics["package_id"]
    if package_ids.null_count() > 0:
        raise ValueError("package_id contains null values.")
    if package_ids.n_unique() != metrics.height:
        raise ValueError("package_id contains duplicates.")

    if not 0 < contamination <= 0.5:
        raise ValueError("contamination must be in (0, 0.5].")

    values = metrics.select(FEATURES).to_numpy().astype(float)

    if not np.isfinite(values).all():
        raise ValueError("Features contain null or non-finite values.")

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
        n_jobs=-1,
    )

    predictions = model.fit_predict(values)
    scores = -model.score_samples(values)

    return (
        metrics.select("package_id")
        .with_columns([
            pl.Series("anomaly_score", scores),
            pl.Series("is_anomaly", predictions == -1),
        ])
        .sort("anomaly_score", descending=True)
    )
