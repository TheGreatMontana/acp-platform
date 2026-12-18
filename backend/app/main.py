"""UACP — FastAPI Modular Monolith Application Entrypoint."""
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings, validate_production_config
from app.db.session import Base, SessionLocal, engine
from app.db.seed import seed_initial_data
from app.modules.auth.router import router as auth_router
from app.modules.cases.router import router as cases_router
from app.modules.governance.router import router as governance_router
from app.modules.intake.router import router as intake_router
from app.modules.public_portal.router import router as public_router


def bootstrap_database():
    settings = get_settings()
    validate_production_config(settings)
    Base.metadata.create_all(bind=engine)
    if settings.environment != "production":
        db = SessionLocal()
        try:
            seed_initial_data(db)
        finally:
            db.close()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    bootstrap_database()
    yield


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0-dev",
    lifespan=lifespan,
    docs_url="/api/v1/docs" if settings.environment != "production" else None,
    openapi_url="/api/v1/openapi.json" if settings.environment != "production" else None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)


@app.middleware("http")
async def security_headers_and_csrf_middleware(request: Request, call_next):
    # Double-submit CSRF enforcement for cookie-authenticated state-changing requests (SEC-05)
    # Note: Only a valid 'Bearer ' Authorization header bypasses cookie auth in deps.py;
    # any non-Bearer Authorization header still falls back to uacp_session cookie and MUST pass CSRF!
    auth_hdr = (request.headers.get("authorization") or "").strip()
    uses_bearer = auth_hdr.lower().startswith("bearer ")
    if (
        request.method in ("POST", "PUT", "PATCH", "DELETE")
        and request.url.path.startswith("/api/v1/")
        and not request.url.path.startswith((
            "/api/v1/auth/login",
            "/api/v1/auth/mfa/verify",
            "/api/v1/intake/anonymous",
            "/api/v1/tracking/",
        ))
        and "uacp_session" in request.cookies
        and not uses_bearer
    ):
        import hmac as _hmac
        csrf_cookie = request.cookies.get("uacp_csrf") or ""
        csrf_header = request.headers.get("x-csrf-token") or ""
        if not csrf_cookie or not csrf_header or not _hmac.compare_digest(csrf_cookie, csrf_header):
            from fastapi.responses import JSONResponse
            return JSONResponse(status_code=403, content={"detail": "CSRF token validation failed."})

    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["Permissions-Policy"] = "geolocation=(), camera=(), microphone=()"
    if settings.environment == "production":
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    if request.url.path.startswith("/api/v1/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health():
    return {"status": "ok", "environment": settings.environment}


app.include_router(public_router)
app.include_router(auth_router)
app.include_router(intake_router)
app.include_router(cases_router)
app.include_router(governance_router)


# Single-container cloud hosting support: serve compiled React SPA when dist directory exists
import os as _os
from fastapi.responses import FileResponse as _FileResponse
from fastapi.staticfiles import StaticFiles as _StaticFiles

_default_dist = _os.path.abspath(_os.path.join(_os.path.dirname(__file__), "..", "..", "frontend", "dist"))
_frontend_dist = _os.path.abspath(_os.getenv("UACP_FRONTEND_DIST", _default_dist))
if _os.path.isdir(_frontend_dist) and _os.path.isfile(_os.path.join(_frontend_dist, "index.html")):
    _assets_dir = _os.path.join(_frontend_dist, "assets")
    if _os.path.isdir(_assets_dir):
        app.mount("/assets", _StaticFiles(directory=_assets_dir), name="assets")
    _art_dir = _os.path.join(_frontend_dist, "art")
    if _os.path.isdir(_art_dir):
        app.mount("/art", _StaticFiles(directory=_art_dir), name="art")

    @app.get("/{full_path:path}")
    def _serve_spa(full_path: str):
        if full_path.startswith(("api/", "health")):
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Not found")
        candidate = _os.path.realpath(_os.path.join(_frontend_dist, full_path))
        if full_path and candidate.startswith(_frontend_dist) and _os.path.isfile(candidate):
            return _FileResponse(candidate)
        return _FileResponse(_os.path.join(_frontend_dist, "index.html"))

