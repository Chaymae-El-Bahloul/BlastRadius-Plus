import os

import pyarrow.dataset as ds
from neo4j import GraphDatabase

CONSTRAINT = (
    "CREATE CONSTRAINT package_id IF NOT EXISTS "
    "FOR (p:Package) REQUIRE p.package_id IS UNIQUE"
)
NODES = """
UNWIND $rows AS r
MERGE (p:Package {package_id: r.package_id})
SET p.ecosystem = r.ecosystem, p.name = r.name
"""
EDGES = """
UNWIND $rows AS r
MATCH (a:Package {package_id: r.source_id})
MATCH (b:Package {package_id: r.target_id})
MERGE (a)-[:DEPENDS_ON]->(b)
"""


def load(driver, path, columns, query):
    total = 0
    for batch in ds.dataset(path).to_batches(columns=columns, batch_size=10_000):
        driver.execute_query(query, rows=batch.to_pylist())
        total += batch.num_rows
        print(f"{path}: {total} lignes envoyées")


def count(driver, query):
    return driver.execute_query(query).records[0][0]


def main():
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    auth = (os.getenv("NEO4J_USER", "neo4j"), os.environ["NEO4J_PASSWORD"])
    with GraphDatabase.driver(uri, auth=auth) as driver:
        driver.verify_connectivity()
        driver.execute_query(CONSTRAINT)
        load(driver, "data/processed/packages.parquet",
             ["package_id", "ecosystem", "name"], NODES)
        load(driver, "data/processed/edges.parquet",
             ["source_id", "target_id"], EDGES)
        print("noeuds :", count(driver, "MATCH (p:Package) RETURN count(p)"))
        print("relations :", count(
            driver, "MATCH (:Package)-[r:DEPENDS_ON]->(:Package) RETURN count(r)"))


if __name__ == "__main__":
    main()
