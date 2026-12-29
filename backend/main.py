from contextlib import asynccontextmanager
from typing import Literal

import httpx
from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException

from .auth import SessionUser, require_user
from .assistance import AssistanceCache, router as assistance_router
from .assessment import router as assessment_router
from .config import load_settings
from .languages import router as languages_router
from .learning import router as learning_router
from .reading import router as reading_router


class Health(BaseModel):
    status: Literal["ok"] = "ok"


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with httpx.AsyncClient(timeout=5.0, follow_redirects=False) as client:
        app.state.auth_client = client
        app.state.assistance_cache = AssistanceCache()
        yield


app = FastAPI(title="ArthAI API", lifespan=lifespan)
app.include_router(reading_router)
app.include_router(assistance_router)
app.include_router(assessment_router)
app.include_router(languages_router)
app.include_router(learning_router)
app.state.settings = load_settings()


@app.middleware("http")
async def prevent_private_api_caching(request: Request, call_next):
    response = await call_next(request)
    path = request.url.path
    if path.startswith("/api/v1/") and path != "/api/v1/languages":
        response.headers["Cache-Control"] = "private, no-store"
    return response


if app.state.settings.allowed_frontend_origin:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[app.state.settings.allowed_frontend_origin],
        allow_methods=["GET", "POST", "PUT", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )


@app.exception_handler(HTTPException)
async def http_error(request: Request, exc: HTTPException):
    code = {401: "invalid_session", 404: "not_found", 409: "stale_revision",
            413: "too_large", 415: "unsupported_media", 422: "invalid_input",
            503: "service_unavailable"}.get(
        exc.status_code, "http_error"
    )
    if exc.status_code == 409 and request.url.path.startswith("/api/v1/reviews/"):
        code = "review_conflict"
    return JSONResponse(
        status_code=exc.status_code,
        headers=exc.headers,
        content={"error": {"code": code, "message": exc.detail, "retryable": exc.status_code == 503}},
    )


@app.get("/health", response_model=Health)
async def health() -> Health:
    return Health()


@app.get("/api/v1/session", response_model=SessionUser)
async def session(user: SessionUser = Depends(require_user)) -> SessionUser:
    return user
