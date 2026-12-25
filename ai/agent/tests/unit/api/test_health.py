from fastapi.testclient import TestClient

from gearpc_agent.config import Settings
from gearpc_agent.main import create_app


def test_health_uses_the_shared_envelope() -> None:
    response = TestClient(create_app(Settings())).get("/health")
    assert response.status_code == 200
    assert response.json() == {"data": {"status": "UP"}, "message": "SUCCESS", "errors": []}
