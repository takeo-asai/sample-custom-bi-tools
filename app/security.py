import os
from collections.abc import Awaitable, Callable

from fastapi import HTTPException, Request, Response
from google.auth.exceptions import GoogleAuthError
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

IAP_CERTS_URL = "https://www.gstatic.com/iap/verify/public_key"
IAP_ISSUER = "https://cloud.google.com/iap"

# Start from the strictest policy; loosen only for a concrete, verified need.
CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    # dads-scroll-shadow inserts HTML containing style="..." attributes, and the DADS date picker
    # has a style="display: none;" attribute on its calendar popover.
    # Only style attributes are allowed inline; <style> elements and scripts stay blocked.
    "style-src-attr 'unsafe-inline'; "
    "img-src 'self'; "
    "font-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "frame-ancestors 'none'"
)

_request = google_requests.Request()


def require_iap(request: Request) -> str:
    """Verify the IAP JWT and return the caller's email. Fails closed.

    Set AUTH_DISABLED=1 only for local development.
    """
    if os.environ.get("AUTH_DISABLED") == "1":
        return "local-dev"

    audience = os.environ.get("IAP_AUDIENCE")
    if not audience:
        raise HTTPException(status_code=503, detail="IAP_AUDIENCE is not configured")

    token = request.headers.get("x-goog-iap-jwt-assertion")
    if not token:
        raise HTTPException(status_code=401, detail="Missing IAP assertion")
    try:
        claims = id_token.verify_token(
            token, _request, audience=audience, certs_url=IAP_CERTS_URL
        )
    except (GoogleAuthError, ValueError) as e:
        raise HTTPException(status_code=401, detail="Invalid IAP assertion") from e
    if claims.get("iss") != IAP_ISSUER:
        raise HTTPException(status_code=401, detail="Invalid IAP issuer")
    return claims["email"]


async def security_headers(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    response.headers["Content-Security-Policy"] = CSP
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response
