from pathlib import Path

from fastapi import APIRouter, Depends, FastAPI
from fastapi.staticfiles import StaticFiles

from . import dashboards
from .example import ec, ec_analysis
from .security import require_iap, security_headers

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
app.middleware("http")(security_headers)

# Endpoints under /api return JSON only and require a verified IAP identity.
api = APIRouter(prefix="/api", dependencies=[Depends(require_iap)])
api.include_router(dashboards.router)
api.include_router(ec.router)
api.include_router(ec_analysis.router)
app.include_router(api)

# Static files (HTML/JS/CSS) are served as they are. Mounted last so /api wins.
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True), name="static")
