from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field


class DeviceOut(BaseModel):
    id: str
    ip: str
    name: str
    alias: str | None = None
    brand: str = "samsung"
    model_name: str | None = None
    model_code: str | None = None
    os_name: str | None = None
    resolution: str | None = None
    api_version: str | None = None
    online: bool = False
    paired: bool = False
    token_auth_support: bool = False
    remote_available: bool = False
    ime_synced_support: bool = False
    developer_mode: bool = False
    sdb_available: bool = False
    port_8002_open: bool = False
    wol_available: bool = False
    last_seen_at: str | None = None
    capabilities: dict[str, Any] = Field(default_factory=dict)


class AddDeviceRequest(BaseModel):
    ip: str
    alias: str | None = None


class UpdateDeviceRequest(BaseModel):
    alias: str | None = None


class ScanRequest(BaseModel):
    subnet: str | None = None
    include_subnet_probe: bool = True


class ScanResult(BaseModel):
    discovered: list[DeviceOut]
    ssdp_candidates: list[str]
    other_lan_media_devices: list[dict[str, str]] = Field(default_factory=list)


class AppOut(BaseModel):
    app_key: str
    name: str
    rest_id: str | None = None
    sdb_app_id: str | None = None
    package_id: str | None = None
    category: str = "App"
    accent: str = "#6366F1"
    monogram: str = "TV"
    icon_url: str | None = None
    version: str | None = None
    running: bool = False
    visible: bool = False
    installed: bool = True
    is_system: bool = False
    favorite: bool = False
    can_launch: bool = True
    can_close: bool = False
    can_uninstall: bool = False
    source: str = "catalog"


class AppPrefsUpdate(BaseModel):
    favorite: bool | None = None


class AppActionRequest(BaseModel):
    app_key: str | None = None
    rest_id: str | None = None
    sdb_app_id: str | None = None
    method: Literal["auto", "rest", "ws", "sdb"] = "auto"


class UninstallAppRequest(BaseModel):
    package_id: str
    sdb_app_id: str | None = None
    app_name: str | None = None
    confirm: bool = False


class ActionResult(BaseModel):
    ok: bool
    message: str
    method_used: str | None = None
    running: bool | None = None
    visible: bool | None = None
    details: dict[str, Any] = Field(default_factory=dict)


class PairRequest(BaseModel):
    timeout_seconds: int = Field(default=35, ge=5, le=90)
    force_new_token: bool = False


class PairResult(BaseModel):
    ok: bool
    paired: bool
    protocol: str | None = None
    message: str


class RemoteKeyRequest(BaseModel):
    key: str
    times: int = Field(default=1, ge=1, le=10)


class RemoteTextRequest(BaseModel):
    text: str = Field(min_length=1, max_length=200)


class ActionLogOut(BaseModel):
    id: int
    device_id: str | None = None
    action: str
    target: str | None = None
    method: str | None = None
    ok: bool
    message: str
    created_at: str


class PinLoginRequest(BaseModel):
    pin: str = Field(min_length=1, max_length=64)


class AuthStatusOut(BaseModel):
    pin_required: bool
    authenticated: bool
