from __future__ import annotations

import asyncio
import json
import re
from typing import Any

from app.adapters.discovery import (
    discover_samsung_tvs,
    probe_samsung_host,
    send_wake_on_lan,
    validate_private_ipv4,
)
from app.adapters.samsung_rest import SamsungRestAdapter
from app.adapters.samsung_sdb import (
    SamsungSdbAdapter,
    extract_wgt_package_id,
    validate_package_id,
)
from app.adapters.samsung_ws import SamsungWebSocketAdapter
from app.catalog import (
    ALTERNATE_REST_IDS,
    CATALOG_BY_KEY,
    CATALOG_BY_REST_ID,
    CATALOG_BY_SDB_ID,
    SAMSUNG_APP_CATALOG,
)
from app.config import settings
from app.db import Database
from app.models import (
    ActionLogOut,
    ActionResult,
    AppOut,
    DeviceOut,
    PairResult,
    ScanResult,
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "_", value.lower()).strip("_")
    return slug or "app"


def _monogram(name: str) -> str:
    words = [w for w in re.split(r"[\s\-_]+", name.strip()) if w]
    if len(words) >= 2:
        return (words[0][0] + words[1][0]).upper()
    if words:
        return words[0][:2].upper()
    return "TV"


def _row_to_device_out(row: dict[str, Any], *, online: bool = False) -> DeviceOut:
    try:
        caps = json.loads(row.get("capabilities_json") or "{}")
    except json.JSONDecodeError:
        caps = {}
    return DeviceOut(
        id=row["id"],
        ip=row["ip"],
        name=row["name"],
        alias=row.get("alias"),
        brand=row.get("brand") or "samsung",
        model_name=row.get("model_name"),
        model_code=row.get("model_code"),
        os_name=row.get("os_name"),
        resolution=row.get("resolution"),
        api_version=row.get("api_version"),
        online=online,
        paired=bool(row.get("token")),
        token_auth_support=bool(row.get("token_auth_support")),
        remote_available=bool(row.get("remote_available")),
        ime_synced_support=bool(row.get("ime_synced_support")),
        developer_mode=bool(row.get("developer_mode")),
        sdb_available=bool(row.get("sdb_available")),
        port_8002_open=bool(row.get("port_8002_open")),
        wol_available=bool(row.get("mac_address")),
        last_seen_at=row.get("last_seen_at"),
        capabilities=caps,
    )


class TVManagerService:
    def __init__(
        self,
        db: Database,
        rest: SamsungRestAdapter | None = None,
        ws: SamsungWebSocketAdapter | None = None,
        sdb: SamsungSdbAdapter | None = None,
    ) -> None:
        self.db = db
        self.rest = rest or SamsungRestAdapter()
        self.ws = ws or SamsungWebSocketAdapter(client_name=settings.client_name)
        self.sdb = sdb or SamsungSdbAdapter(sdb_path=settings.sdb_path)

    async def list_devices(self, check_online: bool = True) -> list[DeviceOut]:
        rows = self.db.list_devices()
        if not rows:
            return []
        if not check_online:
            return [_row_to_device_out(r, online=False) for r in rows]

        async def refresh_one(row: dict[str, Any]) -> DeviceOut:
            live = await probe_samsung_host(row["ip"], self.rest, timeout=0.9)
            if live:
                updated = self.db.upsert_device(live)
                return _row_to_device_out(updated, online=True)
            return _row_to_device_out(row, online=False)

        return list(await asyncio.gather(*(refresh_one(r) for r in rows)))

    async def get_device(self, device_id: str, check_online: bool = True) -> DeviceOut | None:
        row = self.db.get_device(device_id)
        if not row:
            return None
        if check_online:
            live = await probe_samsung_host(row["ip"], self.rest, timeout=1.0)
            if live:
                updated = self.db.upsert_device(live)
                return _row_to_device_out(updated, online=True)
        return _row_to_device_out(row, online=False)

    async def scan_lan(
        self, subnet: str | None = None, include_subnet_probe: bool = True
    ) -> ScanResult:
        target_subnet = subnet or settings.lan_subnet
        discovered_raw, ssdp_ips, other_media = await discover_samsung_tvs(
            target_subnet,
            self.rest,
            include_subnet_probe=include_subnet_probe,
        )
        devices: list[DeviceOut] = []
        for item in discovered_raw:
            saved = self.db.upsert_device(item)
            devices.append(_row_to_device_out(saved, online=True))

        self.db.log_action(
            device_id=None,
            action="scan_lan",
            target=target_subnet,
            method="ssdp+http",
            ok=True,
            message=f"Escaneo completado: {len(devices)} TV(s) Samsung en línea.",
        )
        return ScanResult(
            discovered=devices,
            ssdp_candidates=ssdp_ips,
            other_lan_media_devices=other_media,
        )

    async def add_device(self, ip: str, alias: str | None = None) -> DeviceOut:
        clean_ip = validate_private_ipv4(ip)
        info = await probe_samsung_host(clean_ip, self.rest, timeout=2.0)
        if not info:
            raise ValueError(
                f"No se encontró un televisor Samsung respondiendo en http://{clean_ip}:8001/api/v2/. "
                "Verifica que el televisor esté encendido y en la misma red Wi-Fi/LAN."
            )
        if alias and alias.strip():
            info["alias"] = alias.strip()
        saved = self.db.upsert_device(info)
        if alias and alias.strip():
            saved = self.db.update_device_alias(saved["id"], alias) or saved

        self.db.log_action(
            device_id=saved["id"],
            action="add_device",
            target=clean_ip,
            method="rest",
            ok=True,
            message=f"Televisor agregado: {saved['name']} ({saved.get('model_name') or clean_ip}).",
        )
        return _row_to_device_out(saved, online=True)

    def update_device_alias(self, device_id: str, alias: str | None) -> DeviceOut | None:
        updated = self.db.update_device_alias(device_id, alias)
        if not updated:
            return None
        return _row_to_device_out(updated, online=False)

    def delete_device(self, device_id: str) -> bool:
        deleted = self.db.delete_device(device_id)
        if deleted:
            self.db.log_action(
                device_id=device_id,
                action="delete_device",
                target=device_id,
                method="db",
                ok=True,
                message="Televisor eliminado de la lista local.",
            )
        return deleted

    async def pair_device(
        self, device_id: str, *, timeout_seconds: int = 35, force_new_token: bool = False
    ) -> PairResult:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")

        prefer_secure = bool(row.get("port_8002_open") or row.get("token_auth_support"))
        existing_token = None if force_new_token else row.get("token")

        res = await self.ws.pair(
            row["ip"],
            prefer_secure=prefer_secure,
            existing_token=existing_token,
            timeout_seconds=timeout_seconds,
        )
        if res["ok"] and res.get("token"):
            self.db.set_device_token(device_id, res["token"])
        elif res["ok"] and res.get("protocol") == "ws:8001" and not row.get("token"):
            # Modelos antiguos sin token obligatorio: guardamos marcador simbólico local.
            self.db.set_device_token(device_id, "ws8001-authorized")

        self.db.log_action(
            device_id=device_id,
            action="pair",
            target=row["ip"],
            method=res.get("protocol") or "ws",
            ok=bool(res["ok"]),
            message=res["message"],
        )
        return PairResult(
            ok=bool(res["ok"]),
            paired=bool(res["paired"]),
            protocol=res.get("protocol"),
            message=res["message"],
        )

    async def unpair_device(self, device_id: str) -> bool:
        row = self.db.get_device(device_id)
        if not row:
            return False
        self.db.set_device_token(device_id, None)
        self.db.log_action(
            device_id=device_id,
            action="unpair",
            target=row["ip"],
            method="db",
            ok=True,
            message="Token local eliminado. Volverá a pedir aprobación en pantalla al vincular.",
        )
        return True

    async def get_device_apps(
        self,
        device_id: str,
        *,
        include_system: bool = False,
        include_sdb: bool = True,
    ) -> list[AppOut]:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")

        ip = row["ip"]
        prefs = self.db.get_app_prefs(device_id)
        apps_by_key: dict[str, AppOut] = {}

        # 0. Si el TV tiene SDB activo y se solicita inventario completo,
        # `sdb shell 0 applist` es la fuente de verdad de paquetes realmente instalados
        # (evita "apps fantasma" ya desinstaladas que Smart Hub sigue cacheando en REST/WS).
        sdb_apps: list[dict[str, Any]] = []
        sdb_authoritative = False
        if include_sdb and row.get("sdb_available") and self.sdb.is_installed():
            sdb_apps = await self.sdb.list_apps(ip)
            sdb_authoritative = len(sdb_apps) > 0

        # 1. Sondeo paralelo de REST IDs del catálogo curado para estado en vivo (running/visible)
        probe_pairs: list[tuple[str, str]] = []
        for cat in SAMSUNG_APP_CATALOG:
            ids = ALTERNATE_REST_IDS.get(cat.key) or ([cat.rest_id] if cat.rest_id else [])
            for rid in ids:
                probe_pairs.append((cat.key, rid))

        async def check_rest(key: str, rid: str) -> tuple[str, str, dict[str, Any] | None]:
            st = await self.rest.get_app_status(ip, rid, timeout=1.5)
            return key, rid, st

        rest_results = await asyncio.gather(*(check_rest(k, rid) for k, rid in probe_pairs))
        rest_by_key: dict[str, tuple[str, dict[str, Any]]] = {}
        for key, rid, st in rest_results:
            if st and key not in rest_by_key:
                rest_by_key[key] = (rid, st)

        if sdb_authoritative:
            for item in sdb_apps:
                sdb_id = item["sdb_app_id"]
                is_sys = bool(item["is_system"])
                if is_sys and not include_system:
                    continue
                cat = CATALOG_BY_SDB_ID.get(sdb_id)
                key = cat.key if cat else f"sdb_{_slugify(sdb_id)}"
                if key in apps_by_key:
                    continue
                pref = prefs.get(key)
                rest_hit = rest_by_key.get(key)
                rid = rest_hit[0] if rest_hit else None
                st = rest_hit[1] if rest_hit else None
                pkg_id = None if is_sys else (item.get("package_id") or extract_wgt_package_id(sdb_id))

                apps_by_key[key] = AppOut(
                    app_key=key,
                    name=cat.name if cat else item["name"],
                    rest_id=rid,
                    sdb_app_id=sdb_id,
                    package_id=pkg_id,
                    category=cat.category if cat else ("Sistema" if is_sys else "Tizen App"),
                    accent=cat.accent if cat else ("#64748B" if is_sys else "#8B5CF6"),
                    monogram=cat.monogram if cat else _monogram(item["name"]),
                    version=st.get("version") if st else None,
                    running=bool(st.get("running")) if st else False,
                    visible=bool(st.get("visible")) if st else False,
                    installed=True,
                    is_system=is_sys,
                    favorite=bool(pref["favorite"])
                    if pref
                    else (cat.favorite_default if cat else False),
                    can_launch=not is_sys,
                    can_close=not is_sys and (rid is not None or bool(sdb_id)),
                    can_uninstall=(not is_sys) and (pkg_id is not None),
                    source="rest+sdb" if st else "sdb",
                )
        else:
            for key, (rid, st) in rest_by_key.items():
                cat = CATALOG_BY_KEY[key]
                pref = prefs.get(key)
                apps_by_key[key] = AppOut(
                    app_key=key,
                    name=cat.name,
                    rest_id=rid,
                    sdb_app_id=cat.sdb_app_id,
                    package_id=None,
                    category=cat.category,
                    accent=cat.accent,
                    monogram=cat.monogram,
                    version=st.get("version"),
                    running=bool(st.get("running")),
                    visible=bool(st.get("visible")),
                    installed=True,
                    is_system=False,
                    favorite=bool(pref["favorite"]) if pref else cat.favorite_default,
                    can_launch=True,
                    can_close=True,
                    can_uninstall=False,
                    source="rest",
                )

            # 2. Enriquecimiento vía WebSocket ed.installedApp.get si el TV está vinculado (sin SDB)
            if include_sdb and row.get("token"):
                prefer_secure = bool(row.get("port_8002_open") or row.get("token_auth_support"))
                token = None if row["token"] == "ws8001-authorized" else row["token"]
                ws_apps = await self.ws.list_installed_apps(
                    ip, token=token, prefer_secure=prefer_secure
                )
                for item in ws_apps:
                    rid = item["rest_id"]
                    cat = CATALOG_BY_REST_ID.get(rid)
                    key = cat.key if cat else f"ws_{_slugify(rid)}"
                    if key in apps_by_key:
                        continue
                    pref = prefs.get(key)
                    st = await self.rest.get_app_status(ip, rid, timeout=1.2)
                    apps_by_key[key] = AppOut(
                        app_key=key,
                        name=cat.name if cat else item["name"],
                        rest_id=rid,
                        sdb_app_id=cat.sdb_app_id if cat else None,
                        package_id=None,
                        category=cat.category if cat else "Smart Hub",
                        accent=cat.accent if cat else "#6366F1",
                        monogram=cat.monogram if cat else _monogram(item["name"]),
                        version=st.get("version") if st else None,
                        running=bool(st.get("running")) if st else False,
                        visible=bool(st.get("visible")) if st else False,
                        installed=True,
                        is_system=False,
                        favorite=bool(pref["favorite"])
                        if pref
                        else (cat.favorite_default if cat else False),
                        can_launch=True,
                        can_close=bool(st is not None),
                        can_uninstall=False,
                        source="ws",
                    )

        # Orden: en pantalla -> segundo plano -> favoritas -> alfabético
        result = list(apps_by_key.values())

        # Sincronización perezosa de íconos PNG reales desde el TV (en caché SQLite)
        cached_icons = self.db.list_cached_icon_ids(device_id)
        needed_rest_ids = {
            a.rest_id for a in result if a.rest_id and a.rest_id not in cached_icons
        }
        if include_sdb and row.get("token") and needed_rest_ids and hasattr(self.ws, "fetch_app_icons"):
            prefer_secure = bool(row.get("port_8002_open") or row.get("token_auth_support"))
            token = None if row["token"] == "ws8001-authorized" else row["token"]
            fetched = await self.ws.fetch_app_icons(
                ip,
                token=token,
                prefer_secure=prefer_secure,
                only_rest_ids=needed_rest_ids,
                skip_rest_ids=cached_icons,
            )
            for rid, (icon_path, png_blob) in fetched.items():
                self.db.save_app_icon(device_id, rid, icon_path, png_blob)
                cached_icons.add(rid)

        for app_item in result:
            if app_item.rest_id and app_item.rest_id in cached_icons:
                app_item.icon_url = f"/api/devices/{device_id}/apps/{app_item.rest_id}/icon"

        result.sort(
            key=lambda a: (
                not a.visible,
                not a.running,
                a.is_system,
                not a.favorite,
                a.name.lower(),
            )
        )
        return result

    def get_app_icon(self, device_id: str, rest_id: str) -> bytes | None:
        return self.db.get_app_icon(device_id, rest_id)

    def update_app_prefs(
        self,
        device_id: str,
        app_key: str,
        *,
        favorite: bool | None = None,
    ) -> dict[str, Any]:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")
        cat = CATALOG_BY_KEY.get(app_key)
        return self.db.upsert_app_pref(
            device_id,
            app_key,
            favorite=favorite,
            rest_id=cat.rest_id if cat else None,
            sdb_app_id=cat.sdb_app_id if cat else None,
            name=cat.name if cat else None,
        )

    async def launch_app(
        self,
        device_id: str,
        *,
        app_key: str | None = None,
        rest_id: str | None = None,
        sdb_app_id: str | None = None,
        method: str = "auto",
    ) -> ActionResult:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")

        cat = CATALOG_BY_KEY.get(app_key) if app_key else None
        resolved_rest = rest_id or (cat.rest_id if cat else None)
        resolved_sdb = sdb_app_id or (cat.sdb_app_id if cat else None)
        label = (cat.name if cat else None) or resolved_rest or resolved_sdb or app_key or "app"
        ip = row["ip"]

        ok = False
        msg = "No hay un método disponible para abrir esta aplicación."
        used: str | None = None

        if method in ("auto", "rest") and resolved_rest:
            ok, msg = await self.rest.launch_app(ip, resolved_rest)
            used = "rest"

        if not ok and method in ("auto", "ws") and resolved_rest and row.get("token"):
            prefer_secure = bool(row.get("port_8002_open") or row.get("token_auth_support"))
            token = None if row["token"] == "ws8001-authorized" else row["token"]
            ok, msg = await self.ws.launch_app(
                ip, resolved_rest, token=token, prefer_secure=prefer_secure
            )
            used = "ws"

        if not ok and method in ("auto", "sdb") and resolved_sdb and row.get("sdb_available"):
            ok, msg = await self.sdb.launch_app(ip, resolved_sdb)
            used = "sdb"

        running: bool | None = None
        visible: bool | None = None
        if ok and resolved_rest:
            await asyncio.sleep(1.2)
            st = await self.rest.get_app_status(ip, resolved_rest, timeout=2.0)
            if st:
                running = st["running"]
                visible = st["visible"]

        self.db.log_action(
            device_id=device_id,
            action="launch_app",
            target=label,
            method=used,
            ok=ok,
            message=msg,
        )
        return ActionResult(
            ok=ok,
            message=msg,
            method_used=used,
            running=running,
            visible=visible,
        )

    async def close_app(
        self,
        device_id: str,
        *,
        app_key: str | None = None,
        rest_id: str | None = None,
        sdb_app_id: str | None = None,
        method: str = "auto",
    ) -> ActionResult:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")

        cat = CATALOG_BY_KEY.get(app_key) if app_key else None
        resolved_rest = rest_id or (cat.rest_id if cat else None)
        resolved_sdb = sdb_app_id or (cat.sdb_app_id if cat else None)
        label = (cat.name if cat else None) or resolved_rest or resolved_sdb or app_key or "app"
        ip = row["ip"]

        ok = False
        msg = "No hay un método disponible para cerrar esta aplicación."
        used: str | None = None
        running: bool | None = None
        visible: bool | None = None

        if method in ("auto", "rest") and resolved_rest:
            ok, msg = await self.rest.close_app(ip, resolved_rest)
            used = "rest"
            if ok:
                # Samsung Tizen cierra la app de forma asíncrona (~2-3s).
                for _ in range(6):
                    await asyncio.sleep(0.55)
                    st = await self.rest.get_app_status(ip, resolved_rest, timeout=1.5)
                    if st:
                        running = st["running"]
                        visible = st["visible"]
                        if not st["running"]:
                            msg = f"{label} cerrada correctamente."
                            break

        if (not ok or running is True) and method in ("auto", "sdb") and resolved_sdb and row.get("sdb_available"):
            sdb_ok, sdb_msg = await self.sdb.kill_app(ip, resolved_sdb)
            if sdb_ok:
                ok = True
                used = "sdb"
                msg = f"{label} cerrada por SDB ({sdb_msg})."
                if resolved_rest:
                    await asyncio.sleep(0.8)
                    st = await self.rest.get_app_status(ip, resolved_rest, timeout=1.5)
                    if st:
                        running = st["running"]
                        visible = st["visible"]

        self.db.log_action(
            device_id=device_id,
            action="close_app",
            target=label,
            method=used,
            ok=ok,
            message=msg,
        )
        return ActionResult(
            ok=ok,
            message=msg,
            method_used=used,
            running=running,
            visible=visible,
        )

    async def close_background_apps(self, device_id: str) -> ActionResult:
        apps = await self.get_device_apps(device_id, include_system=False, include_sdb=False)
        bg = [a for a in apps if a.running and not a.visible and a.rest_id]
        if not bg:
            return ActionResult(
                ok=True,
                message="No hay aplicaciones en segundo plano para cerrar.",
                method_used="rest",
                details={"closed": []},
            )
        closed: list[str] = []
        failed: list[str] = []
        for app in bg:
            res = await self.close_app(
                device_id, app_key=app.app_key, rest_id=app.rest_id, method="rest"
            )
            if res.ok and res.running is not True:
                closed.append(app.name)
            else:
                failed.append(app.name)
        return ActionResult(
            ok=len(failed) == 0,
            message=f"Cerradas en segundo plano: {', '.join(closed) or 'ninguna'}.",
            method_used="rest",
            details={"closed": closed, "failed": failed},
        )

    async def uninstall_app(
        self,
        device_id: str,
        *,
        package_id: str,
        sdb_app_id: str | None = None,
        app_name: str | None = None,
        confirm: bool = False,
    ) -> ActionResult:
        if not confirm:
            raise ValueError("Se requiere confirmación expresa (confirm=true) para desinstalar.")

        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")
        if not row.get("sdb_available") or not self.sdb.is_installed():
            raise ValueError(
                "La desinstalación requiere Developer Mode (SDB :26101) activo en este televisor y sdb disponible en el Mac."
            )

        clean_pkg = validate_package_id(package_id)
        ip = row["ip"]
        label = app_name or sdb_app_id or clean_pkg

        # Verificación previa en applist para confirmar que el paquete existe y no es solo sistema
        before_apps = await self.sdb.list_apps(ip)
        before_matches = [
            a for a in before_apps if a["sdb_app_id"].startswith(f"{clean_pkg}.")
        ]
        if not before_matches:
            raise ValueError(
                f"El paquete {clean_pkg} no aparece instalado actualmente en {ip}."
            )
        if all(bool(a["is_system"]) for a in before_matches):
            raise ValueError(
                f"El paquete {clean_pkg} pertenece a componentes de sistema protegidos y no se puede desinstalar."
            )

        ok, raw_msg = await self.sdb.uninstall_package(ip, clean_pkg)

        # Verificación posterior automática en applist
        after_apps = await self.sdb.list_apps(ip)
        remaining = [
            a["sdb_app_id"] for a in after_apps if a["sdb_app_id"].startswith(f"{clean_pkg}.")
        ]
        removed = [
            a["sdb_app_id"]
            for a in before_matches
            if a["sdb_app_id"] not in remaining
        ]
        verified_removed = len(remaining) == 0

        if ok and verified_removed:
            final_ok = True
            msg = (
                f"{label} ({clean_pkg}) desinstalada y verificada en el TV "
                f"({len(removed)} componente(s) removidos)."
            )
        elif ok and not verified_removed:
            final_ok = False
            msg = (
                f"SDB respondió ok para {clean_pkg}, pero aún aparecen entradas en el TV: "
                f"{', '.join(remaining)}."
            )
        else:
            final_ok = False
            msg = f"No se pudo desinstalar {label} ({clean_pkg}): {raw_msg}"

        self.db.log_action(
            device_id=device_id,
            action="uninstall_app",
            target=f"{label} [{clean_pkg}]",
            method="sdb",
            ok=final_ok,
            message=msg,
        )
        return ActionResult(
            ok=final_ok,
            message=msg,
            method_used="sdb",
            details={
                "package_id": clean_pkg,
                "verified_removed": verified_removed,
                "removed_app_ids": removed,
                "remaining_app_ids": remaining,
            },
        )

    async def send_remote_key(
        self, device_id: str, key: str, times: int = 1
    ) -> ActionResult:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")

        prefer_secure = bool(row.get("port_8002_open") or row.get("token_auth_support"))
        token = None if row.get("token") == "ws8001-authorized" else row.get("token")
        ok, msg = await self.ws.send_key(
            row["ip"], key, token=token, prefer_secure=prefer_secure, times=times
        )
        self.db.log_action(
            device_id=device_id,
            action="remote_key",
            target=key,
            method="wss:8002" if prefer_secure else "ws:8001",
            ok=ok,
            message=msg,
        )
        return ActionResult(ok=ok, message=msg, method_used="ws")

    async def send_remote_text(self, device_id: str, text: str) -> ActionResult:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")
        if not row.get("ime_synced_support"):
            return ActionResult(
                ok=False,
                message="Este televisor no reporta soporte de teclado sincronizado (ImeSyncedSupport).",
                method_used="ws",
            )
        prefer_secure = bool(row.get("port_8002_open") or row.get("token_auth_support"))
        token = None if row.get("token") == "ws8001-authorized" else row.get("token")
        ok, msg = await self.ws.send_text(
            row["ip"], text, token=token, prefer_secure=prefer_secure
        )
        self.db.log_action(
            device_id=device_id,
            action="remote_text",
            target=f"len={len(text)}",
            method="ws",
            ok=ok,
            message=msg,
        )
        return ActionResult(ok=ok, message=msg, method_used="ws")

    def wake_device(self, device_id: str) -> ActionResult:
        row = self.db.get_device(device_id)
        if not row:
            raise LookupError("Televisor no encontrado.")
        mac = row.get("mac_address")
        if not mac:
            return ActionResult(
                ok=False,
                message="Este televisor no tiene dirección MAC registrada para Wake-on-LAN.",
                method_used="wol",
            )
        send_wake_on_lan(mac)
        self.db.log_action(
            device_id=device_id,
            action="wake_on_lan",
            target=row["ip"],
            method="wol",
            ok=True,
            message="Paquete mágico Wake-on-LAN enviado a la red local.",
        )
        return ActionResult(
            ok=True,
            message="Paquete Wake-on-LAN enviado. Si el TV soporta encendido por red, despertará en unos segundos.",
            method_used="wol",
        )

    def list_logs(self, device_id: str | None = None, limit: int = 50) -> list[ActionLogOut]:
        rows = self.db.list_logs(device_id=device_id, limit=limit)
        return [
            ActionLogOut(
                id=r["id"],
                device_id=r.get("device_id"),
                action=r["action"],
                target=r.get("target"),
                method=r.get("method"),
                ok=bool(r["ok"]),
                message=r["message"],
                created_at=r["created_at"],
            )
            for r in rows
        ]
