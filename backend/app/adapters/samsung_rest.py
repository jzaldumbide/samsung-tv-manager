from __future__ import annotations

import hashlib
import json
from typing import Any
import httpx


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"true", "1", "yes"}


def _safe_device_id(raw_id: str | None, ip: str) -> str:
    # Deriva un ID estable local sin exponer el DUID/UUID crudo en URLs ni logs.
    seed = (raw_id or ip).strip().encode("utf-8")
    return "tv-" + hashlib.sha256(seed).hexdigest()[:12]


class SamsungRestAdapter:
    """Cliente asíncrono para la API HTTP local de Samsung Smart TV (:8001/api/v2/)."""

    async def get_device_info(self, ip: str, timeout: float = 2.0) -> dict[str, Any] | None:
        url = f"http://{ip}:8001/api/v2/"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return None
                payload = resp.json()
        except Exception:
            return None

        device = payload.get("device") or {}
        if "samsung" not in str(payload.get("type", "")).lower() and not device.get("modelName"):
            return None

        is_support_raw = payload.get("isSupport")
        is_support: dict[str, Any] = {}
        if isinstance(is_support_raw, str):
            try:
                is_support = json.loads(is_support_raw)
            except json.JSONDecodeError:
                is_support = {}
        elif isinstance(is_support_raw, dict):
            is_support = is_support_raw

        # Guardamos capacidades no sensibles; omitimos DUID/SSID/IPs ajenas en capabilities públicas.
        capabilities = {
            "country_code": device.get("countryCode"),
            "network_type": device.get("networkType"),
            "frame_tv_support": _parse_bool(device.get("FrameTVSupport")),
            "voice_support": _parse_bool(device.get("VoiceSupport")),
            "gamepad_support": _parse_bool(device.get("GamePadSupport")),
            "remote_four_directions": _parse_bool(is_support.get("remote_fourDirections")),
            "remote_touchpad": _parse_bool(is_support.get("remote_touchPad")),
            "dmp_available": _parse_bool(is_support.get("DMP_available")),
            "eden_available": _parse_bool(is_support.get("EDEN_available")),
        }

        return {
            "id": _safe_device_id(payload.get("id") or device.get("duid"), ip),
            "ip": ip,
            "name": payload.get("name") or device.get("name") or f"Samsung ({ip})",
            "brand": "samsung",
            "model_name": device.get("modelName"),
            "model_code": device.get("model"),
            "os_name": device.get("OS") or "Tizen",
            "resolution": device.get("resolution"),
            "api_version": payload.get("version"),
            "mac_address": device.get("wifiMac"),
            "token_auth_support": _parse_bool(
                device.get("TokenAuthSupport") or is_support.get("TokenAuthSupport")
            ),
            "remote_available": _parse_bool(is_support.get("remote_available")),
            "ime_synced_support": _parse_bool(
                device.get("ImeSyncedSupport") or is_support.get("ImeSyncedSupport")
            ),
            "developer_mode": _parse_bool(device.get("developerMode")),
            "capabilities": capabilities,
        }

    async def get_app_status(
        self, ip: str, app_id: str, timeout: float = 1.8
    ) -> dict[str, Any] | None:
        url = f"http://{ip}:8001/api/v2/applications/{app_id}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(url)
                if resp.status_code != 200:
                    return None
                data = resp.json()
                return {
                    "id": str(data.get("id") or app_id),
                    "name": data.get("name") or app_id,
                    "running": bool(data.get("running", False)),
                    "visible": bool(data.get("visible", False)),
                    "version": data.get("version"),
                }
        except Exception:
            return None

    async def launch_app(
        self, ip: str, app_id: str, timeout: float = 4.0
    ) -> tuple[bool, str]:
        url = f"http://{ip}:8001/api/v2/applications/{app_id}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(url)
                if 200 <= resp.status_code < 300:
                    return True, f"REST POST aceptado (HTTP {resp.status_code})."
                return False, f"REST POST rechazado (HTTP {resp.status_code})."
        except Exception as exc:
            return False, f"Error REST POST: {exc}"

    async def close_app(
        self, ip: str, app_id: str, timeout: float = 4.0
    ) -> tuple[bool, str]:
        url = f"http://{ip}:8001/api/v2/applications/{app_id}"
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.delete(url)
                if 200 <= resp.status_code < 300:
                    return True, f"REST DELETE aceptado (HTTP {resp.status_code})."
                return False, f"REST DELETE rechazado (HTTP {resp.status_code})."
        except Exception as exc:
            return False, f"Error REST DELETE: {exc}"
