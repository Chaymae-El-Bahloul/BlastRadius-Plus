import pyarrow as pa
import pyarrow.parquet as pq

from blastradius.graph.import_neo4j import EDGES, load


class FakeDriver:
    def __init__(self):
        self.calls = []

    def execute_query(self, query, **params):
        self.calls.append((query, params["rows"]))


def test_load_sends_edges_with_expected_columns(tmp_path):
    path = tmp_path / "edges.parquet"
    pq.write_table(
        pa.table({"source_id": ["npm:a"], "target_id": ["npm:b"], "ecosystem": ["npm"]}),
        path,
    )
    driver = FakeDriver()

    load(driver, path.as_posix(), ["source_id", "target_id"], EDGES)

    assert driver.calls == [(EDGES, [{"source_id": "npm:a", "target_id": "npm:b"}])]


def test_edge_direction_is_source_depends_on_target():
    assert "(a:Package {package_id: r.source_id})" in EDGES
    assert "(b:Package {package_id: r.target_id})" in EDGES
    assert "(a)-[:DEPENDS_ON]->(b)" in EDGES
