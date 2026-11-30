# Parquet schema (data/processed/)

IDs have the form `npm:<name>` (e.g. `npm:express`), so other ecosystems can be added later.

## packages.parquet
| column | type | note |
|---|---|---|
| package_id | string | unique |
| ecosystem | string | `npm` |
| name | string | |

## edges.parquet
| column | type | note |
|---|---|---|
| source_id | string | the package that depends |
| target_id | string | the package it depends on |
| ecosystem | string | `npm` |

`source_id -> target_id` = `(source)-[:DEPENDS_ON]->(target)`.
Direct runtime dependencies only (not dev or peer), at package level, from the latest deps.dev snapshot.

## vulnerabilities.parquet
| column | type | note |
|---|---|---|
| package_id | string | |
| advisory_id | string | |
| advisory_type | string | `GHSA` (vulnerability) or `MAL` (malicious package). The dev sample only contains `GHSA`. |
| severity | string | LOW, MODERATE, HIGH or CRITICAL (GitHub severity) |
| cvss3_score | float | null in about 27 % of rows |
| disclosed | timestamp (UTC) | |

## Not in the data (computed later)
risk_score and pagerank (Samah). Scorecard scores: later, nullable.

## Dev sample limits
Edges are partial (151,617 of about 1.2 million): direct dependents counts are underestimated. No `MAL` advisories, no Scorecard yet.