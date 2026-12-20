import polars as pl
import pytest

from blastradius.ml.anomaly_detection import detect_anomalies


@pytest.fixture
def sample_metrics():
    return pl.DataFrame({
        "package_id": [f"pkg-{i}" for i in range(100)],
        "dependents_direct": [i % 10 for i in range(100)],
        "dependencies_direct": [(i * 3) % 7 for i in range(100)],
        "pagerank": [0.001 + i * 0.0001 for i in range(100)],
    })


def test_returns_all_packages(sample_metrics):
    result = detect_anomalies(sample_metrics)
    assert result.height == 100
    assert result["package_id"].n_unique() == 100


def test_returns_expected_columns(sample_metrics):
    result = detect_anomalies(sample_metrics)
    assert result.columns == [
        "package_id", "anomaly_score", "is_anomaly"
    ]


def test_results_are_reproducible(sample_metrics):
    first = detect_anomalies(sample_metrics)
    second = detect_anomalies(sample_metrics)

    assert first.equals(second)


def test_contamination_controls_anomaly_count(sample_metrics):
    result = detect_anomalies(sample_metrics, contamination=0.10)
    assert result["is_anomaly"].sum() == 10


def test_missing_column_raises_error(sample_metrics):
    incomplete = sample_metrics.drop("pagerank")

    with pytest.raises(ValueError, match="Missing required columns"):
        detect_anomalies(incomplete)


def test_invalid_contamination_raises_error(sample_metrics):
    with pytest.raises(ValueError, match="contamination"):
        detect_anomalies(sample_metrics, contamination=0)


def test_one_package_raises_error():
    one_package = pl.DataFrame({
        "package_id": ["pkg-1"],
        "dependents_direct": [2],
        "dependencies_direct": [3],
        "pagerank": [0.01],
    })

    with pytest.raises(ValueError, match="At least two"):
        detect_anomalies(one_package)


def test_non_finite_features_raise_error():
    invalid = pl.DataFrame({
        "package_id": ["pkg-1", "pkg-2"],
        "dependents_direct": [1, 2],
        "dependencies_direct": [2, 3],
        "pagerank": [float("nan"), 0.01],
    })

    with pytest.raises(ValueError, match="non-finite"):
        detect_anomalies(invalid)


def test_null_package_id_raises_error(sample_metrics):
    invalid = sample_metrics.with_columns(
        pl.when(pl.int_range(pl.len()) == 0)
        .then(None)
        .otherwise(pl.col("package_id"))
        .alias("package_id")
    )

    with pytest.raises(ValueError, match="null values"):
        detect_anomalies(invalid)


def test_duplicate_package_id_raises_error(sample_metrics):
    invalid = sample_metrics.with_columns(
        pl.when(pl.int_range(pl.len()) == 1)
        .then(pl.lit("pkg-0"))
        .otherwise(pl.col("package_id"))
        .alias("package_id")
    )

    with pytest.raises(ValueError, match="duplicates"):
        detect_anomalies(invalid)
