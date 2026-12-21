"""Run Isolation Forest on the real dependency graph metrics."""

import argparse
from pathlib import Path

from blastradius.graph.loader import load_ecosystem
from blastradius.graph.metrics import compute_metrics
from blastradius.ml.anomaly_detection import detect_anomalies


def main():
    parser = argparse.ArgumentParser(
        description="Detect structurally unusual packages with Isolation Forest."
    )
    parser.add_argument("--data-dir", default="data/processed")
    parser.add_argument("--output", default="results/anomaly_scores.parquet")
    parser.add_argument("--contamination", type=float, default=0.05)
    parser.add_argument("--random-state", type=int, default=42)
    args = parser.parse_args()

    ecosystem, package_ids = load_ecosystem(args.data_dir)
    metrics = compute_metrics(ecosystem, package_ids)

    results = detect_anomalies(
        metrics,
        contamination=args.contamination,
        random_state=args.random_state,
    )

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    results.write_parquet(output)

    anomaly_count = results["is_anomaly"].sum()

    print(f"Packages analyzed: {results.height}")
    print(f"Anomalies detected: {anomaly_count}")
    print(f"Contamination parameter: {args.contamination}")
    print(f"Results saved to: {output}")


if __name__ == "__main__":
    main()
