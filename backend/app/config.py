from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BASE_DIR.parent

load_dotenv(PROJECT_DIR / ".env")
load_dotenv(BASE_DIR / ".env")


def _default_sdb_path() -> str:
    env_val = os.getenv("SDB_PATH")
    if env_val:
        return env_val
    candidates = (
        Path("/usr/local/bin/sdb"),
        Path.home() / ".tizen-extension-platform/server/sdktools/data/tools/sdb",
    )
    for cand in candidates:
        if cand.is_file():
            return str(cand)
    return "/usr/local/bin/sdb"


@dataclass(frozen=True)
class Settings:
    host: str = os.getenv("HOST", "127.0.0.1")
    port: int = int(os.getenv("PORT", "8765"))
    lan_subnet: str = os.getenv("LAN_SUBNET", "192.168.1.0/24")
    client_name: str = os.getenv("CLIENT_NAME", "SamsungTVManager")
    sdb_path: str = _default_sdb_path()
    db_path: Path = Path(
        os.getenv("DB_PATH", str(BASE_DIR / "data" / "smart_tv_manager.db"))
    )
    frontend_dist: Path = Path(
        os.getenv("FRONTEND_DIST", str(PROJECT_DIR / "frontend" / "dist"))
    )
    app_pin: str = os.getenv("APP_PIN", "")
    session_secret: str = os.getenv("SESSION_SECRET", "")
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8765,http://127.0.0.1:8765",
        ).split(",")
        if origin.strip()
    )


settings = Settings()
