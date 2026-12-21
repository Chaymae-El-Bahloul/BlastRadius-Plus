import pytest
from fastapi.testclient import TestClient
from blastradius.api.main import app

client = TestClient(app)

@pytest.mark.parametrize("url", ["/", "/health", "/api/top-risk/pagerank?limit=5"])
def test_get(url):
    assert client.get(url).status_code == 200

def test_stats():
    assert client.get("/api/stats").status_code in (200, 404)