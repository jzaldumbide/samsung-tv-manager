from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from fastapi import Request, Response

SESSION_COOKIE = "stvm_session"
SESSION_TTL_SECONDS = 60 * 60 * 24 * 14  # 14 días


class PinAuthManager:
    """Autenticación opcional por PIN para despliegue en LAN (QNAP / móvil)."""

    def __init__(self, pin: str, secret: str) -> None:
        self.pin = pin.strip()
        self.secret = (secret.strip() or hashlib.sha256(self.pin.encode("utf-8")).hexdigest())
        self._failed_attempts: dict[str, list[float]] = {}

    @property
    def enabled(self) -> bool:
        return bool(self.pin)

    def _sign(self, payload: str) -> str:
        return hmac.new(
            self.secret.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def create_session_token(self) -> str:
        exp = int(time.time()) + SESSION_TTL_SECONDS
        nonce = secrets.token_hex(8)
        payload = f"{exp}.{nonce}"
        return f"{payload}.{self._sign(payload)}"

    def verify_session_token(self, token: str | None) -> bool:
        if not self.enabled:
            return True
        if not token:
            return False
        parts = token.split(".")
        if len(parts) != 3:
            return False
        exp_str, nonce, sig = parts
        try:
            exp = int(exp_str)
        except ValueError:
            return False
        if exp < int(time.time()):
            return False
        expected = self._sign(f"{exp_str}.{nonce}")
        return hmac.compare_digest(sig, expected)

    def is_request_authenticated(self, request: Request) -> bool:
        if not self.enabled:
            return True
        cookie_val = request.cookies.get(SESSION_COOKIE)
        return self.verify_session_token(cookie_val)

    def check_pin(self, client_key: str, candidate: str) -> tuple[bool, str]:
        if not self.enabled:
            return True, "PIN no requerido."
        now = time.time()
        window = [t for t in self._failed_attempts.get(client_key, []) if now - t < 60.0]
        if len(window) >= 6:
            self._failed_attempts[client_key] = window
            return False, "Demasiados intentos fallidos. Espera 1 minuto e intenta nuevamente."

        if hmac.compare_digest(candidate.strip(), self.pin):
            self._failed_attempts.pop(client_key, None)
            return True, "Sesión iniciada correctamente."

        window.append(now)
        self._failed_attempts[client_key] = window
        return False, "PIN incorrecto."

    def set_session_cookie(self, response: Response) -> None:
        token = self.create_session_token()
        response.set_cookie(
            key=SESSION_COOKIE,
            value=token,
            httponly=True,
            samesite="strict",
            max_age=SESSION_TTL_SECONDS,
            path="/",
        )

    def clear_session_cookie(self, response: Response) -> None:
        response.delete_cookie(key=SESSION_COOKIE, path="/")
