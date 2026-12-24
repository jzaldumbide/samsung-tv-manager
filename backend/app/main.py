from __future__ import annotations

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from app.auth import PinAuthManager
from app.config import settings
from app.db import Database
from app.models import (
    ActionLogOut,
    ActionResult,
    AddDeviceRequest,
    AppActionRequest,
    AppOut,
    AppPrefsUpdate,
    AuthStatusOut,
    DeviceOut,
    PairRequest,
    PairResult,
    PinLoginRequest,
    RemoteKeyRequest,
    RemoteTextRequest,
    ScanRequest,
    ScanResult,
    UninstallAppRequest,
    UpdateDeviceRequest,
)
from app.services.tv_manager import TVManagerService

PUBLIC_API_PATHS = {"/api/health", "/api/auth/status", "/api/auth/login", "/api/auth/logout"}


def create_app(
    service: TVManagerService | None = None,
    *,
    app_pin: str | None = None,
    session_secret: str | None = None,
) -> FastAPI:
    app = FastAPI(
        title="Samsung Smart TV Manager API",
        version="1.2.0",
        description="Local Docker-ready Smart Home hub and visual remote control for Samsung Tizen Smart TVs.",
    )

    auth = PinAuthManager(
        pin=settings.app_pin if app_pin is None else app_pin,
        secret=settings.session_secret if session_secret is None else session_secret,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Content-Type", "X-Requested-With"],
    )

    @app.middleware("http")
    async def auth_and_csrf_middleware(request: Request, call_next):
        path = request.url.path
        if path.startswith("/api/") and path not in PUBLIC_API_PATHS:
            if auth.enabled and not auth.is_request_authenticated(request):
                return JSONResponse(
                    status_code=401,
                    content={"detail": "PIN requerido para operar en red local."},
                )
        return await call_next(request)

    tv_service = service or TVManagerService(Database(settings.db_path))

    @app.get("/api/health")
    async def health() -> dict[str, object]:
        return {
            "status": "ok",
            "default_subnet": settings.lan_subnet,
            "client_name": settings.client_name,
            "sdb_installed": tv_service.sdb.is_installed(),
            "pin_required": auth.enabled,
        }

    @app.get("/api/auth/status", response_model=AuthStatusOut)
    async def auth_status(request: Request) -> AuthStatusOut:
        return AuthStatusOut(
            pin_required=auth.enabled,
            authenticated=auth.is_request_authenticated(request),
        )

    @app.post("/api/auth/login", response_model=AuthStatusOut)
    async def auth_login(req: PinLoginRequest, request: Request, response: Response) -> AuthStatusOut:
        client_ip = request.client.host if request.client else "unknown"
        ok, msg = auth.check_pin(client_ip, req.pin)
        if not ok:
            raise HTTPException(status_code=401, detail=msg)
        if auth.enabled:
            auth.set_session_cookie(response)
        return AuthStatusOut(pin_required=auth.enabled, authenticated=True)

    @app.post("/api/auth/logout", response_model=AuthStatusOut)
    async def auth_logout(response: Response) -> AuthStatusOut:
        auth.clear_session_cookie(response)
        return AuthStatusOut(pin_required=auth.enabled, authenticated=not auth.enabled)

    @app.get("/api/devices", response_model=list[DeviceOut])
    async def list_devices(check_online: bool = Query(default=True)) -> list[DeviceOut]:
        return await tv_service.list_devices(check_online=check_online)

    @app.post("/api/devices/scan", response_model=ScanResult)
    async def scan_devices(req: ScanRequest) -> ScanResult:
        try:
            return await tv_service.scan_lan(
                subnet=req.subnet,
                include_subnet_probe=req.include_subnet_probe,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/devices", response_model=DeviceOut)
    async def add_device(req: AddDeviceRequest) -> DeviceOut:
        try:
            return await tv_service.add_device(req.ip, alias=req.alias)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/devices/{device_id}", response_model=DeviceOut)
    async def get_device(device_id: str) -> DeviceOut:
        dev = await tv_service.get_device(device_id, check_online=True)
        if not dev:
            raise HTTPException(status_code=404, detail="Televisor no encontrado.")
        return dev

    @app.patch("/api/devices/{device_id}", response_model=DeviceOut)
    async def update_device(device_id: str, req: UpdateDeviceRequest) -> DeviceOut:
        dev = tv_service.update_device_alias(device_id, req.alias)
        if not dev:
            raise HTTPException(status_code=404, detail="Televisor no encontrado.")
        return dev

    @app.delete("/api/devices/{device_id}")
    async def delete_device(device_id: str) -> dict[str, bool]:
        if not tv_service.delete_device(device_id):
            raise HTTPException(status_code=404, detail="Televisor no encontrado.")
        return {"deleted": True}

    @app.post("/api/devices/{device_id}/pair", response_model=PairResult)
    async def pair_device(device_id: str, req: PairRequest) -> PairResult:
        try:
            return await tv_service.pair_device(
                device_id,
                timeout_seconds=req.timeout_seconds,
                force_new_token=req.force_new_token,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.delete("/api/devices/{device_id}/pair")
    async def unpair_device(device_id: str) -> dict[str, bool]:
        if not await tv_service.unpair_device(device_id):
            raise HTTPException(status_code=404, detail="Televisor no encontrado.")
        return {"unpaired": True}

    @app.post("/api/devices/{device_id}/wake", response_model=ActionResult)
    async def wake_device(device_id: str) -> ActionResult:
        try:
            return tv_service.wake_device(device_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/devices/{device_id}/apps", response_model=list[AppOut])
    async def list_device_apps(
        device_id: str,
        include_system: bool = Query(default=False),
        include_sdb: bool = Query(default=True),
    ) -> list[AppOut]:
        try:
            return await tv_service.get_device_apps(
                device_id,
                include_system=include_system,
                include_sdb=include_sdb,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/devices/{device_id}/apps/{rest_id}/icon")
    async def get_app_icon(device_id: str, rest_id: str) -> Response:
        blob = tv_service.get_app_icon(device_id, rest_id)
        if not blob:
            raise HTTPException(status_code=404, detail="Ícono no disponible en caché.")
        return Response(
            content=blob,
            media_type="image/png",
            headers={"Cache-Control": "public, max-age=86400"},
        )

    @app.patch("/api/devices/{device_id}/apps/{app_key}/prefs")
    async def update_app_prefs(
        device_id: str, app_key: str, req: AppPrefsUpdate
    ) -> dict[str, object]:
        try:
            pref = tv_service.update_app_prefs(
                device_id,
                app_key,
                favorite=req.favorite,
            )
            return {
                "app_key": app_key,
                "favorite": bool(pref.get("favorite")),
            }
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/devices/{device_id}/apps/launch", response_model=ActionResult)
    async def launch_app(device_id: str, req: AppActionRequest) -> ActionResult:
        try:
            return await tv_service.launch_app(
                device_id,
                app_key=req.app_key,
                rest_id=req.rest_id,
                sdb_app_id=req.sdb_app_id,
                method=req.method,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/devices/{device_id}/apps/close", response_model=ActionResult)
    async def close_app(device_id: str, req: AppActionRequest) -> ActionResult:
        try:
            return await tv_service.close_app(
                device_id,
                app_key=req.app_key,
                rest_id=req.rest_id,
                sdb_app_id=req.sdb_app_id,
                method=req.method,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/devices/{device_id}/apps/close-background", response_model=ActionResult)
    async def close_background(device_id: str) -> ActionResult:
        try:
            return await tv_service.close_background_apps(device_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/devices/{device_id}/apps/uninstall", response_model=ActionResult)
    async def uninstall_app(device_id: str, req: UninstallAppRequest) -> ActionResult:
        try:
            return await tv_service.uninstall_app(
                device_id,
                package_id=req.package_id,
                sdb_app_id=req.sdb_app_id,
                app_name=req.app_name,
                confirm=req.confirm,
            )
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/devices/{device_id}/remote/key", response_model=ActionResult)
    async def remote_key(device_id: str, req: RemoteKeyRequest) -> ActionResult:
        try:
            return await tv_service.send_remote_key(device_id, req.key, times=req.times)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.post("/api/devices/{device_id}/remote/text", response_model=ActionResult)
    async def remote_text(device_id: str, req: RemoteTextRequest) -> ActionResult:
        try:
            return await tv_service.send_remote_text(device_id, req.text)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

    @app.get("/api/logs", response_model=list[ActionLogOut])
    async def list_logs(
        device_id: str | None = Query(default=None),
        limit: int = Query(default=40, ge=1, le=200),
    ) -> list[ActionLogOut]:
        return tv_service.list_logs(device_id=device_id, limit=limit)

    # Sirve el build de producción del frontend si existe
    if settings.frontend_dist.is_dir():
        app.mount(
            "/",
            StaticFiles(directory=str(settings.frontend_dist), html=True),
            name="frontend",
        )

    return app


app = create_app()
