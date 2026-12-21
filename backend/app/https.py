"""NFR-02: HTTPS only. The hosting platform ends TLS and tells us the original scheme in
X-Forwarded-Proto; plain-HTTP requests are redirected and browsers are told to use HTTPS."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse


class ForceHTTPS(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        if request.headers.get("x-forwarded-proto", "https") == "http":
            url = request.url.replace(scheme="https")
            return RedirectResponse(str(url), status_code=308)
        response = await call_next(request)
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response
