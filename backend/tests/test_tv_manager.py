from __future__ import annotations

from pathlib import Path
from typing import Any
import pytest

from app.db import Database
from app.services.tv_manager import TVManagerService


class FakeRestAdapter:
    def __init__(self) -> None:
        self.app_states: dict[str, dict[str, Any]] = {
            "111299001912": {
                "id": "111299001912",
                "name": "YouTube",
                "running": True,
                "visible": True,
                "version": "2.1.491",
            },
            "3201901017640": {
                "id": "3201901017640",
                "name": "Disney+",
                "running": True,
                "visible": False,
                "version": "26.4.0",
            },
            "11101200001": {
                "id": "11101200001",
                "name": "Netflix",
                "running": False,
                "visible": False,
                "version": "7.0.000",
            },
        }

    async def get_device_info(self, ip: str, timeout: float = 2.0) -> dict[str, Any] | None:
        if ip != "192.168.1.14":
            return None
        return {
            "id": "tv-mock-14",
            "ip": ip,
            "name": "[TV]bedroom",
            "brand": "samsung",
            "model_name": "UN49MU6100",
            "model_code": "17_KANTM_UHD_BASIC",
            "os_name": "Tizen",
            "resolution": "3840x2160",
            "api_version": "2.0.25",
            "mac_address": "AA:BB:CC:DD:EE:FF",
            "token_auth_support": True,
            "remote_available": True,
            "ime_synced_support": True,
            "developer_mode": True,
            "capabilities": {"country_code": "EC"},
        }

    async def get_app_status(
        self, ip: str, app_id: str, timeout: float = 1.8
    ) -> dict[str, Any] | None:
        return self.app_states.get(app_id)

    async def launch_app(self, ip: str, app_id: str, timeout: float = 4.0) -> tuple[bool, str]:
        if app_id in self.app_states:
            for item in self.app_states.values():
                item["visible"] = False
            self.app_states[app_id]["running"] = True
            self.app_states[app_id]["visible"] = True
            return True, "REST POST aceptado (HTTP 200)."
        return False, "HTTP 404"

    async def close_app(self, ip: str, app_id: str, timeout: float = 4.0) -> tuple[bool, str]:
        if app_id in self.app_states:
            self.app_states[app_id]["running"] = False
            self.app_states[app_id]["visible"] = False
            return True, "REST DELETE aceptado (HTTP 200)."
        return False, "HTTP 404"


class FakeWsAdapter:
    async def pair(self, ip: str, **kwargs: Any) -> dict[str, Any]:
        return {
            "ok": True,
            "paired": True,
            "token": "secret-token-never-exposed",
            "protocol": "wss:8002",
            "message": "Televisor vinculado correctamente.",
        }

    async def send_key(self, ip: str, key: str, **kwargs: Any) -> tuple[bool, str]:
        return True, f"Tecla {key} enviada (1x)."

    async def send_text(self, ip: str, text: str, **kwargs: Any) -> tuple[bool, str]:
        return True, "Texto enviado."

    async def list_installed_apps(self, ip: str, **kwargs: Any) -> list[dict[str, Any]]:
        return []

    async def launch_app(self, ip: str, app_id: str, **kwargs: Any) -> tuple[bool, str]:
        return True, "WS launch ok"


class FakeSdbAdapter:
    def __init__(self, installed_apps: list[dict[str, Any]] | None = None) -> None:
        self._installed = installed_apps is not None
        self.apps: list[dict[str, Any]] = list(installed_apps or [])

    def is_installed(self) -> bool:
        return self._installed

    async def list_apps(self, ip: str) -> list[dict[str, Any]]:
        return list(self.apps)

    async def uninstall_package(self, ip: str, package_id: str) -> tuple[bool, str]:
        self.apps = [a for a in self.apps if not a["sdb_app_id"].startswith(f"{package_id}.")]
        return True, "install_percent 100\nkey[end] val[ok]"


@pytest.mark.asyncio
async def test_full_lifecycle_without_exposing_secrets(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    async def fake_check_tcp(ip: str, port: int, timeout: float = 0.45) -> bool:
        return port in (8002, 26101)

    monkeypatch.setattr("app.adapters.discovery.check_tcp_port", fake_check_tcp)

    db = Database(tmp_path / "test.db")
    service = TVManagerService(
        db,
        rest=FakeRestAdapter(),  # type: ignore[arg-type]
        ws=FakeWsAdapter(),  # type: ignore[arg-type]
        sdb=FakeSdbAdapter(),  # type: ignore[arg-type]
    )

    dev = await service.add_device("192.168.1.14", alias="Dormitorio")
    assert dev.alias == "Dormitorio"
    assert dev.paired is False
    assert "token" not in dev.model_dump()
    assert "mac_address" not in dev.model_dump()

    pair_res = await service.pair_device(dev.id)
    assert pair_res.ok is True
    assert pair_res.paired is True

    dev_after = await service.get_device(dev.id)
    assert dev_after is not None and dev_after.paired is True

    apps = await service.get_device_apps(dev.id, include_sdb=False)
    by_key = {a.app_key: a for a in apps}
    assert by_key["youtube"].visible is True
    assert by_key["disney_plus"].running is True
    assert by_key["disney_plus"].visible is False
    assert by_key["youtube"].favorite is True

    # Actualizar preferencia de favorita
    service.update_app_prefs(dev.id, "netflix", favorite=False)
    apps2 = await service.get_device_apps(dev.id, include_sdb=False)
    assert {a.app_key: a for a in apps2}["netflix"].favorite is False

    # Cerrar YouTube
    close_res = await service.close_app(dev.id, app_key="youtube", rest_id="111299001912")
    assert close_res.ok is True
    assert close_res.running is False

    # Abrir Netflix
    launch_res = await service.launch_app(dev.id, app_key="netflix", rest_id="11101200001")
    assert launch_res.ok is True
    assert launch_res.visible is True

    # Limpiar segundo plano (Disney+)
    bg_res = await service.close_background_apps(dev.id)
    assert bg_res.ok is True
    assert "Disney+" in bg_res.details["closed"]


@pytest.mark.asyncio
async def test_uninstall_requires_confirm_and_verifies_removal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    async def fake_check_tcp(ip: str, port: int, timeout: float = 0.45) -> bool:
        return port in (8002, 26101)

    monkeypatch.setattr("app.adapters.discovery.check_tcp_port", fake_check_tcp)

    sdb = FakeSdbAdapter(
        installed_apps=[
            {
                "name": "Tubi",
                "sdb_app_id": "3KA0pm7a7V.TubiTV",
                "package_id": "3KA0pm7a7V",
                "is_system": False,
            },
            {
                "name": "preview service",
                "sdb_app_id": "3KA0pm7a7V.preview",
                "package_id": None,
                "is_system": True,
            },
            {
                "name": "Internet",
                "sdb_app_id": "org.tizen.browser",
                "package_id": None,
                "is_system": False,
            },
        ]
    )
    service = TVManagerService(
        Database(tmp_path / "uninstall.db"),
        rest=FakeRestAdapter(),  # type: ignore[arg-type]
        ws=FakeWsAdapter(),  # type: ignore[arg-type]
        sdb=sdb,  # type: ignore[arg-type]
    )

    dev = await service.add_device("192.168.1.14")
    apps = await service.get_device_apps(dev.id, include_system=False)
    by_key = {a.app_key: a for a in apps}
    assert by_key["tubi"].can_uninstall is True
    assert by_key["tubi"].package_id == "3KA0pm7a7V"
    assert by_key["browser"].can_uninstall is False

    # Sin confirmación falla
    with pytest.raises(ValueError):
        await service.uninstall_app(dev.id, package_id="3KA0pm7a7V", confirm=False)

    # Con confirmación desinstala y verifica en applist (incluyendo servicio compañero)
    res = await service.uninstall_app(
        dev.id, package_id="3KA0pm7a7V", app_name="Tubi", confirm=True
    )
    assert res.ok is True
    assert res.details["verified_removed"] is True
    assert set(res.details["removed_app_ids"]) == {"3KA0pm7a7V.TubiTV", "3KA0pm7a7V.preview"}

