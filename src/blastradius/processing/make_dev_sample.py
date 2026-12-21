from pathlib import Path
import polars as pl

RAW, OUT = Path("data/raw"), Path("data/processed")
OUT.mkdir(parents=True, exist_ok=True)

edges = (
    pl.read_csv(RAW / "edges_sample.csv")
    .drop_nulls()
    .filter(
        (pl.col("source_name") != "-") &
        (pl.col("target_name") != "-")
    )
    .filter(pl.col("source_name") != pl.col("target_name"))
    .unique()
    .select(
        (pl.lit("npm:") + pl.col("source_name")).alias("source_id"),
        (pl.lit("npm:") + pl.col("target_name")).alias("target_id"),
        pl.lit("npm").alias("ecosystem"),
    )
)

vulns = (
    pl.read_csv(
        RAW / "vulns_npm.csv",
        schema_overrides={"disclosed": pl.String, "cvss3_score": pl.Float64},
    )
    .drop_nulls(["advisory_id", "name"])
    .with_columns(
        pl.col("disclosed")
        .str.replace(r" UTC$", "")
        .str.to_datetime("%Y-%m-%d %H:%M:%S%.f", strict=False)
        .dt.replace_time_zone("UTC")
    )
    .unique()
    .select(
        (pl.lit("npm:") + pl.col("name")).alias("package_id"),
        "advisory_id",
        pl.col("advisory_id").str.extract(r"^([A-Za-z]+)-", 1).alias("advisory_type"),
        "severity", "cvss3_score", "disclosed",
    )
)

packages = (
    pl.concat([edges["source_id"], edges["target_id"], vulns["package_id"]])
    .unique()
    .to_frame("package_id")
    .with_columns(
        pl.lit("npm").alias("ecosystem"),
        pl.col("package_id").str.replace("^npm:", "").alias("name"),
    )
)

edges.write_parquet(OUT / "edges.parquet")
vulns.write_parquet(OUT / "vulnerabilities.parquet")
packages.write_parquet(OUT / "packages.parquet")
print(f"packages={packages.height}  edges={edges.height}  vulnerabilities={vulns.height}")