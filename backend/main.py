"""FastAPI application entry point."""
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .api.routes import router
from .models import db
from .services import jobs
from .storage import local


@asynccontextmanager
async def lifespan(app: FastAPI):
    local.ensure_dirs()
    db.connect()
    jobs.mark_interrupted_jobs()
    stop_event = threading.Event()
    cleanup = threading.Thread(target=jobs.cleanup_loop, args=(stop_event,), daemon=True)
    cleanup.start()
    yield
    stop_event.set()
    jobs._executor.shutdown(wait=False, cancel_futures=True)


app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description="Zero-cost cloud media downloader API. Authorized sources only.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-API-Key"],
    expose_headers=["Content-Disposition", "Content-Length"],
)

app.include_router(router)


@app.exception_handler(RequestValidationError)
async def validation_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"detail": {"code": "VALIDATION_ERROR", "message": "Invalid request body or parameters."}},
    )


if config.FRONTEND_DIR.is_dir():
    # Same-origin deployment (Docker / local): the API also serves the UI.
    app.mount("/", StaticFiles(directory=str(config.FRONTEND_DIR), html=True), name="frontend")
else:
    @app.get("/")
    def root() -> dict:
        return {"service": config.APP_NAME, "docs": "/docs", "health": f"{config.API_PREFIX}/health"}
