from __future__ import annotations

import asyncio
import base64
import json
import re
import ssl
from typing import Any
import websockets

VALID_KEY_RE = re.compile(r"^KEY_[A-Z0-9_]{1,32}$")


def _encode_b64(text: str) -> str:
    return base64.b64encode(text.encode("utf-8")).decode("ascii")


def _build_insecure_local_ssl() -> ssl.SSLContext:
    # Los televisores Samsung en LAN usan un certificado TLS autofirmado en el puerto 8002.
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    return ctx


class SamsungWebSocketAdapter:
    """Control remoto oficial y gestión de apps por WebSocket (8002 TLS / 8001 WS)."""

    def __init__(self, client_name: str = "SmartTVManager") -> None:
        self.client_name = client_name

    def _ws_url(self, ip: str, secure: bool, token: str | None = None) -> str:
        scheme = "wss" if secure else "ws"
        port = 8002 if secure else 8001
        name_b64 = _encode_b64(self.client_name)
        url = f"{scheme}://{ip}:{port}/api/v2/channels/samsung.remote.control?name={name_b64}"
        if token and secure:
            url += f"&token={token}"
        return url

    async def _connect_once(
        self,
        ip: str,
        *,
        secure: bool,
        token: str | None,
        timeout: float,
    ) -> tuple[Any, dict[str, Any]]:
        url = self._ws_url(ip, secure=secure, token=token)
        ssl_ctx = _build_insecure_local_ssl() if secure else None
        ws = await websockets.connect(
            url,
            ssl=ssl_ctx,
            open_timeout=min(timeout, 8.0),
            close_timeout=3.0,
            ping_interval=None,
        )
        try:
            raw = await asyncio.wait_for(ws.recv(), timeout=timeout)
            msg = json.loads(raw)
            return ws, msg
        except Exception:
            await ws.close()
            raise

    async def pair(
        self,
        ip: str,
        *,
        prefer_secure: bool = True,
        existing_token: str | None = None,
        timeout_seconds: int = 35,
    ) -> dict[str, Any]:
        """Inicia vinculación oficial. Muestra popup 'Permitir' en el TV si falta token."""
        attempts = [prefer_secure, not prefer_secure]
        last_error = "No se pudo establecer conexión WebSocket con el televisor."

        for secure in attempts:
            try:
                ws, msg = await self._connect_once(
                    ip,
                    secure=secure,
                    token=existing_token if secure else None,
                    timeout=float(timeout_seconds),
                )
            except asyncio.TimeoutError:
                last_error = (
                    "Tiempo agotado esperando que aceptes la solicitud en la pantalla del TV."
                )
                continue
            except Exception as exc:
                last_error = f"Error conectando por {'wss:8002' if secure else 'ws:8001'}: {exc}"
                continue

            try:
                event = msg.get("event", "")
                if event == "ms.channel.connect":
                    token = (msg.get("data") or {}).get("token") or existing_token
                    return {
                        "ok": True,
                        "paired": True,
                        "token": token,
                        "protocol": "wss:8002" if secure else "ws:8001",
                        "message": "Televisor vinculado correctamente.",
                    }
                if event == "ms.channel.unauthorized":
                    last_error = (
                        "El televisor rechazó la autorización. "
                        "Asegúrate de elegir 'Permitir' en pantalla o revisar "
                        "Ajustes > General > Gestor de dispositivos externos > Lista de dispositivos."
                    )
                    continue
                if event == "ms.channel.timeOut":
                    last_error = "El aviso en el televisor expiró antes de ser aceptado."
                    continue
                last_error = f"Respuesta inesperada del TV: {event or msg}"
            finally:
                await ws.close()

        return {
            "ok": False,
            "paired": False,
            "token": None,
            "protocol": None,
            "message": last_error,
        }

    async def send_key(
        self,
        ip: str,
        key: str,
        *,
        token: str | None,
        prefer_secure: bool = True,
        times: int = 1,
    ) -> tuple[bool, str]:
        clean_key = key.strip().upper()
        if not VALID_KEY_RE.match(clean_key):
            return False, f"Tecla no permitida: {key}"

        secure = prefer_secure
        try:
            ws, msg = await self._connect_once(
                ip, secure=secure, token=token, timeout=6.0
            )
        except Exception as exc:
            if secure:
                try:
                    secure = False
                    ws, msg = await self._connect_once(
                        ip, secure=False, token=None, timeout=6.0
                    )
                except Exception as exc2:
                    return False, f"No se pudo conectar al control remoto WS: {exc2}"
            else:
                return False, f"No se pudo conectar al control remoto WS: {exc}"

        try:
            if msg.get("event") != "ms.channel.connect":
                return (
                    False,
                    "El televisor requiere vinculación previa (acepta el aviso en pantalla).",
                )

            payload = {
                "method": "ms.remote.control",
                "params": {
                    "Cmd": "Click",
                    "DataOfCmd": clean_key,
                    "Option": "false",
                    "TypeOfRemote": "SendRemoteKey",
                },
            }
            for i in range(times):
                await ws.send(json.dumps(payload))
                if i + 1 < times:
                    await asyncio.sleep(0.18)
            await asyncio.sleep(0.12)
            return True, f"Tecla {clean_key} enviada ({times}x)."
        finally:
            await ws.close()

    async def send_text(
        self,
        ip: str,
        text: str,
        *,
        token: str | None,
        prefer_secure: bool = True,
    ) -> tuple[bool, str]:
        try:
            ws, msg = await self._connect_once(
                ip, secure=prefer_secure, token=token, timeout=6.0
            )
        except Exception as exc:
            return False, f"No se pudo conectar por WebSocket para enviar texto: {exc}"

        try:
            if msg.get("event") != "ms.channel.connect":
                return False, "Televisor no autorizado; vincúlalo primero."

            payload = {
                "method": "ms.remote.control",
                "params": {
                    "Cmd": _encode_b64(text),
                    "DataOfCmd": "base64",
                    "TypeOfRemote": "SendInputString",
                },
            }
            await ws.send(json.dumps(payload))
            await asyncio.sleep(0.15)
            return True, "Texto enviado al campo activo del televisor."
        finally:
            await ws.close()

    async def list_installed_apps(
        self,
        ip: str,
        *,
        token: str | None,
        prefer_secure: bool = True,
    ) -> list[dict[str, Any]]:
        try:
            ws, msg = await self._connect_once(
                ip, secure=prefer_secure, token=token, timeout=6.0
            )
        except Exception:
            return []

        try:
            if msg.get("event") != "ms.channel.connect":
                return []

            req = {
                "method": "ms.channel.emit",
                "params": {
                    "event": "ed.installedApp.get",
                    "to": "host",
                },
            }
            await ws.send(json.dumps(req))
            for _ in range(4):
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=3.0)
                except asyncio.TimeoutError:
                    break
                data = json.loads(raw)
                if data.get("event") == "ed.installedApp.get":
                    apps = (data.get("data") or {}).get("data") or []
                    return [
                        {
                            "rest_id": str(a.get("appId") or ""),
                            "name": a.get("name") or str(a.get("appId") or ""),
                            "app_type": a.get("app_type"),
                            "icon": a.get("icon") or None,
                        }
                        for a in apps
                        if a.get("appId")
                    ]
            return []
        finally:
            await ws.close()

    async def fetch_app_icons(
        self,
        ip: str,
        *,
        token: str | None,
        prefer_secure: bool = True,
        only_rest_ids: set[str] | None = None,
        skip_rest_ids: set[str] | None = None,
    ) -> dict[str, tuple[str, bytes]]:
        """Obtiene los íconos PNG reales instalados en el TV (ed.apps.icon) en una sola sesión WS."""
        try:
            ws, msg = await self._connect_once(
                ip, secure=prefer_secure, token=token, timeout=6.0
            )
        except Exception:
            return {}

        skip = skip_rest_ids or set()
        results: dict[str, tuple[str, bytes]] = {}
        try:
            if msg.get("event") != "ms.channel.connect":
                return {}

            await ws.send(
                json.dumps(
                    {
                        "method": "ms.channel.emit",
                        "params": {"event": "ed.installedApp.get", "to": "host"},
                    }
                )
            )
            apps: list[dict[str, Any]] = []
            for _ in range(4):
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout=3.0)
                except asyncio.TimeoutError:
                    break
                data = json.loads(raw)
                if data.get("event") == "ed.installedApp.get":
                    apps = (data.get("data") or {}).get("data") or []
                    break

            targets: list[tuple[str, str]] = []
            for a in apps:
                rid = str(a.get("appId") or "")
                icon_path = str(a.get("icon") or "")
                if not rid or not icon_path or rid in skip:
                    continue
                if only_rest_ids is not None and rid not in only_rest_ids:
                    continue
                targets.append((rid, icon_path))

            for rid, icon_path in targets[:24]:
                await ws.send(
                    json.dumps(
                        {
                            "method": "ms.channel.emit",
                            "params": {
                                "event": "ed.apps.icon",
                                "to": "host",
                                "data": {"iconPath": icon_path},
                            },
                        }
                    )
                )
                for _ in range(3):
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=2.0)
                    except asyncio.TimeoutError:
                        break
                    resp = json.loads(raw)
                    if resp.get("event") == "ed.apps.icon":
                        b64 = (resp.get("data") or {}).get("imageBase64")
                        if b64:
                            try:
                                results[rid] = (icon_path, base64.b64decode(b64))
                            except Exception:
                                pass
                        break
            return results
        finally:
            await ws.close()

    async def launch_app(
        self,
        ip: str,
        app_id: str,
        *,
        token: str | None,
        prefer_secure: bool = True,
    ) -> tuple[bool, str]:
        try:
            ws, msg = await self._connect_once(
                ip, secure=prefer_secure, token=token, timeout=6.0
            )
        except Exception as exc:
            return False, f"No se pudo conectar por WebSocket: {exc}"

        try:
            if msg.get("event") != "ms.channel.connect":
                return False, "Televisor no autorizado; vincúlalo primero."

            req = {
                "method": "ms.channel.emit",
                "params": {
                    "event": "ed.apps.launch",
                    "to": "host",
                    "data": {
                        "appId": app_id,
                        "action_type": "DEEP_LINK",
                    },
                },
            }
            await ws.send(json.dumps(req))
            await asyncio.sleep(0.25)
            return True, f"Solicitud de lanzamiento WebSocket enviada para {app_id}."
        finally:
            await ws.close()
