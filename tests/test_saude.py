from fastapi.testclient import TestClient

from app.main import create_app


def test_saude():
    r = TestClient(create_app()).get("/saude")
    assert r.status_code == 200 and r.json() == {"status": "ok"}
