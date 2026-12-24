from __future__ import annotations

import asyncio
import ipaddress
import re
from pathlib import Path
from typing import Any

APPLIST_LINE_RE = re.compile(r"^\s*'([^']*)'\s+'([^']+)'\s*$")
SAFE_APP_ID_RE = re.compile(r"^[A-Za-z0-9._-]{2,128}$")
SAFE_PACKAGE_ID_RE = re.compile(r"^[A-Za-z0-9]{10}$")

SYSTEM_PREFIXES = (
    "org.tizen.",
    "org.volt.",
    "com.samsung.",
    "adplatform.",
    "hdmicec-",
    "rcr-",
    "ug-",
)

SYSTEM_SUFFIXES = (
    "Service",
    ".service",
    ".preview",
    "PreviewService",
    "previewTileService",
)

# Apps duplicadas o componentes internos de fábrica que NO deben mostrarse como apps instalables/desinstalables
HIDDEN_INTERNAL_SDB_IDS = {
    "RN1MCdNq8t.Netflix",
    "org.tizen.netflixlowmem",
    "aQjWjLsPaO.MultiScreenWebLauncher",
    "bDDv6kviVw.SmartTV",
    "tIwHl2Yic7.emanual",
    "jLU2jKvbyN.PrivacyChoices",
}

# Paquetes protegidos que nunca deben desinstalarse desde la app
PROTECTED_PACKAGE_IDS = {
    "aQjWjLsPaO",  # MultiScreenWebLauncher
    "bDDv6kviVw",  # Epop-2017UHD
    "tIwHl2Yic7",  # e-Manual
    "jLU2jKvbyN",  # PrivacyChoices
}

# Apps del sistema visibles que SÍ son útiles para el usuario (no desinstalables por SDB)
USER_VISIBLE_SYSTEM_IDS = {
    "org.tizen.browser",
    "org.tizen.netflix-app",
}


def extract_wgt_package_id(sdb_app_id: str | None) -> str | None:
    """Extrae el ID de paquete WGT de 10 caracteres (ej. '9Ur5IzDKqV') si la app es elegible."""
    if not sdb_app_id or "." not in sdb_app_id:
        return None
    if sdb_app_id.startswith(SYSTEM_PREFIXES) or sdb_app_id in HIDDEN_INTERNAL_SDB_IDS:
        return None
    prefix = sdb_app_id.split(".", 1)[0]
    if not SAFE_PACKAGE_ID_RE.match(prefix):
        return None
    if prefix in PROTECTED_PACKAGE_IDS:
        return None
    return prefix


def validate_package_id(package_id: str) -> str:
    clean = package_id.strip()
    if not SAFE_PACKAGE_ID_RE.match(clean):
        raise ValueError(
            "El ID de paquete para desinstalar por SDB debe tener exactamente 10 caracteres alfanuméricos."
        )
    if clean in PROTECTED_PACKAGE_IDS:
        raise ValueError(
            f"El paquete {clean} está protegido como componente interno del televisor."
        )
    return clean


def parse_applist_output(raw_output: str) -> list[dict[str, Any]]:
    apps: list[dict[str, Any]] = []
    seen: set[str] = set()
    for line in raw_output.splitlines():
        clean = line.rstrip("\r\n")
        match = APPLIST_LINE_RE.match(clean)
        if not match:
            continue
        name, app_id = match.group(1).strip(), match.group(2).strip()
        if not app_id or app_id in seen:
            continue
        seen.add(app_id)

        is_system = (
            app_id in HIDDEN_INTERNAL_SDB_IDS
            or (
                app_id not in USER_VISIBLE_SYSTEM_IDS
                and (
                    not name
                    or name.lower()
                    in {"service", "ui-application", "service-application", "preview service"}
                    or app_id.startswith(SYSTEM_PREFIXES)
                    or app_id.endswith(SYSTEM_SUFFIXES)
                    or "." not in app_id
                )
            )
        )
        apps.append(
            {
                "name": name or app_id,
                "sdb_app_id": app_id,
                "package_id": None if is_system else extract_wgt_package_id(app_id),
                "is_system": is_system,
            }
        )
    return apps


def validate_sdb_app_id(app_id: str) -> str:
    clean = app_id.strip()
    if not SAFE_APP_ID_RE.match(clean):
        raise ValueError(f"Identificador de aplicación SDB inválido: {app_id!r}")
    return clean


class SamsungSdbAdapter:
    """Adaptador SDB opcional para televisores Samsung con Developer Mode activo."""

    def __init__(self, sdb_path: str) -> None:
        self.sdb_path = Path(sdb_path)

    def is_installed(self) -> bool:
        return self.sdb_path.is_file()

    def _target(self, ip: str) -> str:
        addr = ipaddress.ip_address(ip.strip())
        if addr.version != 4 or not addr.is_private:
            raise ValueError("SDB solo puede apuntar a una IPv4 privada.")
        return f"{addr}:26101"

    async def _exec(self, args: list[str], timeout: float = 8.0) -> tuple[int, str, str]:
        if not self.is_installed():
            return 127, "", "Binario sdb no encontrado en SDB_PATH."
        proc = await asyncio.create_subprocess_exec(
            str(self.sdb_path),
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.communicate()
            return 124, "", "Timeout ejecutando sdb."
        return (
            proc.returncode or 0,
            stdout_b.decode("utf-8", "replace"),
            stderr_b.decode("utf-8", "replace"),
        )

    async def connect(self, ip: str) -> tuple[bool, str]:
        target = self._target(ip)
        rc, out, err = await self._exec(["connect", target], timeout=6.0)
        combined = (out + " " + err).strip()
        ok = rc == 0 and ("connected" in combined.lower() or "already" in combined.lower())
        return ok, combined

    async def _run_on_target(
        self, ip: str, cmd_args: list[str], timeout: float = 8.0
    ) -> tuple[int, str, str]:
        target = self._target(ip)
        rc, out, err = await self._exec(["-s", target, *cmd_args], timeout=timeout)
        if rc != 0 and "target not found" in (out + err).lower():
            connected, _ = await self.connect(ip)
            if connected:
                rc, out, err = await self._exec(["-s", target, *cmd_args], timeout=timeout)
        return rc, out, err

    async def list_apps(self, ip: str) -> list[dict[str, Any]]:
        rc, out, _ = await self._run_on_target(ip, ["shell", "0", "applist"], timeout=10.0)
        if rc != 0:
            return []
        return parse_applist_output(out)

    async def launch_app(self, ip: str, sdb_app_id: str) -> tuple[bool, str]:
        clean = validate_sdb_app_id(sdb_app_id)
        rc, out, err = await self._run_on_target(
            ip, ["shell", "0", "was_execute", clean], timeout=8.0
        )
        text = (out + " " + err).strip()
        ok = rc == 0 and ("launched" in text.lower() or "resumed" in text.lower())
        return ok, text or f"sdb rc={rc}"

    async def kill_app(self, ip: str, sdb_app_id: str) -> tuple[bool, str]:
        clean = validate_sdb_app_id(sdb_app_id)
        rc, out, err = await self._run_on_target(
            ip, ["shell", "0", "was_kill", clean], timeout=8.0
        )
        text = (out + " " + err).strip()
        ok = rc == 0 and "error" not in text.lower() and "failed" not in text.lower()
        return ok, text or f"sdb rc={rc}"

    async def uninstall_package(self, ip: str, package_id: str) -> tuple[bool, str]:
        clean = validate_package_id(package_id)
        rc, out, err = await self._run_on_target(
            ip, ["uninstall", clean], timeout=25.0
        )
        text = (out + "\n" + err).strip()
        lower = text.lower()
        ok = (
            rc == 0
            and "val[ok]" in lower
            and "failed" not in lower
            and "error" not in lower
        )
        return ok, text or f"sdb uninstall rc={rc}"
