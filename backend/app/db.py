from __future__ import annotations

import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Database:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self.connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS devices (
                    id TEXT PRIMARY KEY,
                    ip TEXT NOT NULL UNIQUE,
                    name TEXT NOT NULL,
                    alias TEXT,
                    brand TEXT NOT NULL DEFAULT 'samsung',
                    model_name TEXT,
                    model_code TEXT,
                    os_name TEXT,
                    resolution TEXT,
                    api_version TEXT,
                    token TEXT,
                    mac_address TEXT,
                    token_auth_support INTEGER NOT NULL DEFAULT 0,
                    remote_available INTEGER NOT NULL DEFAULT 0,
                    ime_synced_support INTEGER NOT NULL DEFAULT 0,
                    developer_mode INTEGER NOT NULL DEFAULT 0,
                    sdb_available INTEGER NOT NULL DEFAULT 0,
                    port_8002_open INTEGER NOT NULL DEFAULT 0,
                    capabilities_json TEXT NOT NULL DEFAULT '{}',
                    last_seen_at TEXT,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS app_prefs (
                    device_id TEXT NOT NULL,
                    app_key TEXT NOT NULL,
                    rest_id TEXT,
                    sdb_app_id TEXT,
                    name TEXT,
                    favorite INTEGER NOT NULL DEFAULT 0,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (device_id, app_key),
                    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS action_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    device_id TEXT,
                    action TEXT NOT NULL,
                    target TEXT,
                    method TEXT,
                    ok INTEGER NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS app_icons (
                    device_id TEXT NOT NULL,
                    rest_id TEXT NOT NULL,
                    icon_path TEXT NOT NULL,
                    png_blob BLOB NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (device_id, rest_id),
                    FOREIGN KEY (device_id) REFERENCES devices(id) ON DELETE CASCADE
                );
                """
            )

    def upsert_device(self, data: dict[str, Any]) -> dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM devices WHERE id = ? OR ip = ?",
                (data["id"], data["ip"]),
            ).fetchone()

            if existing:
                device_id = existing["id"]
                conn.execute(
                    """
                    UPDATE devices
                    SET ip = ?,
                        name = ?,
                        model_name = COALESCE(?, model_name),
                        model_code = COALESCE(?, model_code),
                        os_name = COALESCE(?, os_name),
                        resolution = COALESCE(?, resolution),
                        api_version = COALESCE(?, api_version),
                        mac_address = COALESCE(?, mac_address),
                        token_auth_support = ?,
                        remote_available = ?,
                        ime_synced_support = ?,
                        developer_mode = ?,
                        sdb_available = ?,
                        port_8002_open = ?,
                        capabilities_json = ?,
                        last_seen_at = ?
                    WHERE id = ?
                    """,
                    (
                        data["ip"],
                        data["name"],
                        data.get("model_name"),
                        data.get("model_code"),
                        data.get("os_name"),
                        data.get("resolution"),
                        data.get("api_version"),
                        data.get("mac_address"),
                        int(bool(data.get("token_auth_support", False))),
                        int(bool(data.get("remote_available", False))),
                        int(bool(data.get("ime_synced_support", False))),
                        int(bool(data.get("developer_mode", False))),
                        int(bool(data.get("sdb_available", False))),
                        int(bool(data.get("port_8002_open", False))),
                        json.dumps(data.get("capabilities", {}), ensure_ascii=False),
                        now,
                        device_id,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM devices WHERE id = ?", (device_id,)
                ).fetchone()
            else:
                conn.execute(
                    """
                    INSERT INTO devices (
                        id, ip, name, alias, brand, model_name, model_code, os_name,
                        resolution, api_version, mac_address, token_auth_support,
                        remote_available, ime_synced_support, developer_mode,
                        sdb_available, port_8002_open, capabilities_json,
                        last_seen_at, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        data["id"],
                        data["ip"],
                        data["name"],
                        data.get("alias"),
                        data.get("brand", "samsung"),
                        data.get("model_name"),
                        data.get("model_code"),
                        data.get("os_name"),
                        data.get("resolution"),
                        data.get("api_version"),
                        data.get("mac_address"),
                        int(bool(data.get("token_auth_support", False))),
                        int(bool(data.get("remote_available", False))),
                        int(bool(data.get("ime_synced_support", False))),
                        int(bool(data.get("developer_mode", False))),
                        int(bool(data.get("sdb_available", False))),
                        int(bool(data.get("port_8002_open", False))),
                        json.dumps(data.get("capabilities", {}), ensure_ascii=False),
                        now,
                        now,
                    ),
                )
                row = conn.execute(
                    "SELECT * FROM devices WHERE id = ?", (data["id"],)
                ).fetchone()

        return dict(row) if row else {}

    def list_devices(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM devices ORDER BY created_at ASC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_device(self, device_id: str) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT * FROM devices WHERE id = ?", (device_id,)
            ).fetchone()
        return dict(row) if row else None

    def update_device_alias(self, device_id: str, alias: str | None) -> dict[str, Any] | None:
        clean = alias.strip() if alias and alias.strip() else None
        with self.connect() as conn:
            conn.execute(
                "UPDATE devices SET alias = ? WHERE id = ?",
                (clean, device_id),
            )
            row = conn.execute(
                "SELECT * FROM devices WHERE id = ?", (device_id,)
            ).fetchone()
        return dict(row) if row else None

    def set_device_token(self, device_id: str, token: str | None) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE devices SET token = ? WHERE id = ?",
                (token, device_id),
            )

    def delete_device(self, device_id: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM devices WHERE id = ?", (device_id,))
            conn.execute("DELETE FROM app_prefs WHERE device_id = ?", (device_id,))
            conn.execute("DELETE FROM app_icons WHERE device_id = ?", (device_id,))
        return cur.rowcount > 0

    def list_cached_icon_ids(self, device_id: str) -> set[str]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT rest_id FROM app_icons WHERE device_id = ?", (device_id,)
            ).fetchall()
        return {row["rest_id"] for row in rows}

    def get_app_icon(self, device_id: str, rest_id: str) -> bytes | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT png_blob FROM app_icons WHERE device_id = ? AND rest_id = ?",
                (device_id, rest_id),
            ).fetchone()
        return bytes(row["png_blob"]) if row else None

    def save_app_icon(
        self, device_id: str, rest_id: str, icon_path: str, png_blob: bytes
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO app_icons (device_id, rest_id, icon_path, png_blob, updated_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(device_id, rest_id) DO UPDATE SET
                    icon_path = excluded.icon_path,
                    png_blob = excluded.png_blob,
                    updated_at = excluded.updated_at
                """,
                (device_id, rest_id, icon_path, png_blob, utc_now_iso()),
            )

    def get_app_prefs(self, device_id: str) -> dict[str, dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT * FROM app_prefs WHERE device_id = ?", (device_id,)
            ).fetchall()
        return {row["app_key"]: dict(row) for row in rows}

    def upsert_app_pref(
        self,
        device_id: str,
        app_key: str,
        *,
        favorite: bool | None = None,
        rest_id: str | None = None,
        sdb_app_id: str | None = None,
        name: str | None = None,
    ) -> dict[str, Any]:
        now = utc_now_iso()
        with self.connect() as conn:
            existing = conn.execute(
                "SELECT * FROM app_prefs WHERE device_id = ? AND app_key = ?",
                (device_id, app_key),
            ).fetchone()
            if existing:
                new_fav = int(favorite) if favorite is not None else existing["favorite"]
                conn.execute(
                    """
                    UPDATE app_prefs
                    SET favorite = ?,
                        rest_id = COALESCE(?, rest_id),
                        sdb_app_id = COALESCE(?, sdb_app_id),
                        name = COALESCE(?, name),
                        updated_at = ?
                    WHERE device_id = ? AND app_key = ?
                    """,
                    (new_fav, rest_id, sdb_app_id, name, now, device_id, app_key),
                )
            else:
                conn.execute(
                    """
                    INSERT INTO app_prefs (
                        device_id, app_key, rest_id, sdb_app_id, name,
                        favorite, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        device_id,
                        app_key,
                        rest_id,
                        sdb_app_id,
                        name,
                        int(bool(favorite)),
                        now,
                    ),
                )
            row = conn.execute(
                "SELECT * FROM app_prefs WHERE device_id = ? AND app_key = ?",
                (device_id, app_key),
            ).fetchone()
        return dict(row) if row else {}

    def log_action(
        self,
        *,
        device_id: str | None,
        action: str,
        target: str | None,
        method: str | None,
        ok: bool,
        message: str,
    ) -> None:
        with self.connect() as conn:
            conn.execute(
                """
                INSERT INTO action_logs (device_id, action, target, method, ok, message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (device_id, action, target, method, int(ok), message, utc_now_iso()),
            )
            conn.execute(
                """
                DELETE FROM action_logs
                WHERE id NOT IN (SELECT id FROM action_logs ORDER BY id DESC LIMIT 200)
                """
            )

    def list_logs(self, device_id: str | None = None, limit: int = 50) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if device_id:
                rows = conn.execute(
                    "SELECT * FROM action_logs WHERE device_id = ? ORDER BY id DESC LIMIT ?",
                    (device_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM action_logs ORDER BY id DESC LIMIT ?",
                    (limit,),
                ).fetchall()
        return [dict(r) for r in rows]
