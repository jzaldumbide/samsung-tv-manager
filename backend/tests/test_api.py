from pathlib import Path
from fastapi.testclient import TestClient

from app.db import Database
from app.main import create_app
from app.services.tv_manager import TVManagerService
from tests.test_tv_manager import FakeRestAdapter, FakeSdbAdapter, FakeWsAdapter


def test_api_endpoints_with_mock_service(tmp_path: Path, monkeypatch):
    async def fake_check_tcp(ip: str, port: int, timeout: float = 0.45) -> bool:
        return port == 8002

    monkeypatch.setattr("app.adapters.discovery.check_tcp_port", fake_check_tcp)

    service = TVManagerService(
        Database(tmp_path / "api.db"),
        rest=FakeRestAdapter(),  # type: ignore[arg-type]
        ws=FakeWsAdapter(),  # type: ignore[arg-type]
        sdb=FakeSdbAdapter(),  # type: ignore[arg-type]
    )
    client = TestClient(create_app(service))

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # Rechaza IP pública
    bad = client.post("/api/devices", json={"ip": "8.8.8.8"})
    assert bad.status_code == 400

    # Agrega TV mock
    added = client.post("/api/devices", json={"ip": "192.168.1.14", "alias": "Dormitorio"})
    assert added.status_code == 200
    dev_id = added.json()["id"]

    # Vincula
    paired = client.post(f"/api/devices/{dev_id}/pair", json={"timeout_seconds": 15})
    assert paired.status_code == 200
    assert paired.json()["paired"] is True

    # Lista apps
    apps = client.get(f"/api/devices/{dev_id}/apps")
    assert apps.status_code == 200
    assert len(apps.json()) >= 3

    # Envía tecla remota
    key_res = client.post(f"/api/devices/{dev_id}/remote/key", json={"key": "KEY_VOLUP", "times": 1})
    assert key_res.status_code == 200
    assert key_res.json()["ok"] is True

    # Logs disponibles
    logs = client.get(f"/api/logs?device_id={dev_id}")
    assert logs.status_code == 200
    assert len(logs.json()) >= 2


def test_pin_auth_protects_lan_endpoints(tmp_path: Path):
    service = TVManagerService(
        Database(tmp_path / "pin.db"),
        rest=FakeRestAdapter(),  # type: ignore[arg-type]
        ws=FakeWsAdapter(),  # type: ignore[arg-type]
        sdb=FakeSdbAdapter(),  # type: ignore[arg-type]
    )
    client = TestClient(create_app(service, app_pin="2468", session_secret="test-secret"))

    # /api/health y /api/auth/status son públicos
    assert client.get("/api/health").json()["pin_required"] is True
    assert client.get("/api/auth/status").json() == {
        "pin_required": True,
        "authenticated": False,
    }

    # Endpoints protegidos devuelven 401 sin login
    assert client.get("/api/devices").status_code == 401

    # PIN incorrecto falla
    assert client.post("/api/auth/login", json={"pin": "0000"}).status_code == 401

    # PIN correcto crea cookie HttpOnly y habilita acceso
    login = client.post("/api/auth/login", json={"pin": "2468"})
    assert login.status_code == 200
    assert login.json()["authenticated"] is True
    assert client.get("/api/devices").status_code == 200

    # Logout vuelve a bloquear
    client.post("/api/auth/logout")
    assert client.get("/api/devices").status_code == 401
