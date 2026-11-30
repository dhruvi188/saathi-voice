import re
import secrets

from fastapi import HTTPException
from starlette.datastructures import MutableHeaders
from starlette.requests import HTTPConnection, Request
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Message, Receive, Scope, Send

API_PREFIX = "/api/"
SESSION_COOKIE = "saathi_session"
SESSION_MAX_AGE_SECONDS = 90 * 24 * 60 * 60
SESSION_TOKEN = re.compile(r"[A-Za-z0-9_-]{43}")
TOO_LARGE = "This upload is too large. Please send a smaller file."


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


def is_valid_session_id(value: str) -> bool:
    return SESSION_TOKEN.fullmatch(value) is not None


def session_cookie(session_id: str, secure: bool) -> str:
    cookie = f"{SESSION_COOKIE}={session_id}; Path=/api; Max-Age={SESSION_MAX_AGE_SECONDS}; HttpOnly; SameSite=Lax"
    return f"{cookie}; Secure" if secure else cookie


def session_id_of(request: Request) -> str:
    return request.state.session_id


def session_was_presented(request: Request) -> bool:
    return request.state.session_presented


class SessionCookieMiddleware:
    def __init__(self, app: ASGIApp, secure: bool) -> None:
        self.app = app
        self.secure = secure

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or not scope["path"].startswith(API_PREFIX):
            await self.app(scope, receive, send)
            return
        presented = HTTPConnection(scope).cookies.get(SESSION_COOKIE, "")
        is_presented = is_valid_session_id(presented)
        session_id = presented if is_presented else new_session_id()
        scope.setdefault("state", {}).update(session_id=session_id, session_presented=is_presented)
        if is_presented:
            await self.app(scope, receive, send)
            return
        cookie = session_cookie(session_id, self.secure)

        async def send_with_cookie(message: Message) -> None:
            if message["type"] == "http.response.start":
                MutableHeaders(scope=message).append("set-cookie", cookie)
            await send(message)

        await self.app(scope, receive, send_with_cookie)


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        is_api = scope["path"].startswith(API_PREFIX)

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                headers["X-Content-Type-Options"] = "nosniff"
                headers["X-Frame-Options"] = "DENY"
                headers["Referrer-Policy"] = "no-referrer"
                if is_api:
                    headers["Cache-Control"] = "no-store"
            await send(message)

        await self.app(scope, receive, send_with_headers)


class BodySizeLimitMiddleware:
    def __init__(self, app: ASGIApp, max_bytes: int) -> None:
        self.app = app
        self.max_bytes = max_bytes

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        declared = HTTPConnection(scope).headers.get("content-length", "")
        if declared.isdigit() and int(declared) > self.max_bytes:
            await JSONResponse({"detail": TOO_LARGE}, status_code=413)(scope, receive, send)
            return
        received = 0

        async def limited_receive() -> Message:
            nonlocal received
            message = await receive()
            if message["type"] == "http.request":
                received += len(message.get("body", b""))
                if received > self.max_bytes:
                    raise HTTPException(status_code=413, detail=TOO_LARGE)
            return message

        await self.app(scope, limited_receive, send)
