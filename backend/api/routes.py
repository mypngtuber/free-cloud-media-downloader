"""HTTP API routes."""
import secrets
import shutil
import threading
import time
from collections import OrderedDict

import yt_dlp
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse

from .. import config
from ..models import db
from ..models.schemas import JobCreate, ProbeRequest
from ..services import downloader, jobs, security
from ..storage import local

router = APIRouter(prefix=config.API_PREFIX)
_STARTED_AT = time.time()

# Probe results are cached briefly to keep preview cheap without a database table.
_probe_cache: OrderedDict[str, tuple[float, dict]] = OrderedDict()
_probe_lock = threading.Lock()
_PROBE_TTL = 300
_PROBE_MAX = 100


def client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def rate_limit(request: Request) -> None:
    allowed, retry = security.request_limiter.check(client_ip(request))
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={"code": "RATE_LIMITED", "message": f"Too many requests. Retry in {retry}s."},
            headers={"Retry-After": str(retry)},
        )


def _key_valid(provided: str | None) -> bool:
    value = provided or ""
    if config.ADMIN_API_KEY and secrets.compare_digest(value, config.ADMIN_API_KEY):
        return True
    return secrets.compare_digest(value, config.CLIENT_API_KEY)


def require_key(x_api_key: str | None = Header(default=None)) -> None:
    if _key_valid(x_api_key):
        return
    raise HTTPException(
        status_code=401,
        detail={"code": "UNAUTHORIZED", "message": "Missing or invalid X-API-Key header."},
    )


def _probe(url: str, force: bool = False) -> dict:
    now = time.monotonic()
    with _probe_lock:
        cached = _probe_cache.get(url)
        if cached and not force and now - cached[0] < _PROBE_TTL:
            _probe_cache.move_to_end(url)
            return cached[1]
    summary = downloader.summarize(downloader.probe(url))
    with _probe_lock:
        _probe_cache[url] = (now, summary)
        _probe_cache.move_to_end(url)
        while len(_probe_cache) > _PROBE_MAX:
            _probe_cache.popitem(last=False)
    return summary


def _media_error(exc: downloader.DownloadError) -> HTTPException:
    return HTTPException(
        status_code=exc.http_status,
        detail={"code": exc.code, "message": exc.message},
    )


@router.get("/health")
def health() -> dict:
    try:
        db.fetch_one("SELECT 1 AS ok")
        database = "ok"
    except Exception:  # noqa: BLE001
        database = "error"
    return {
        "status": "ok" if database == "ok" else "degraded",
        "version": config.APP_VERSION,
        "uptime_seconds": int(time.time() - _STARTED_AT),
        "database": database,
        "yt_dlp": yt_dlp.version.__version__,
        "ffmpeg": shutil.which("ffmpeg") or config.FFMPEG_LOCATION,
        "deno": shutil.which("deno"),
        "max_filesize_mb": config.MAX_FILESIZE_MB,
        "job_ttl_minutes": config.JOB_TTL_MINUTES,
        "allowed_hosts": config.ALLOWED_HOSTS,
    }


@router.post("/probe", dependencies=[Depends(require_key), Depends(rate_limit)])
def probe_media(body: ProbeRequest) -> dict:
    try:
        url = security.validate_media_url(body.url)
        return _probe(url)
    except security.ValidationError as exc:
        raise HTTPException(
            status_code=400, detail={"code": exc.code, "message": exc.message}
        )
    except downloader.DownloadError as exc:
        raise _media_error(exc)


@router.post("/jobs", status_code=201, dependencies=[Depends(require_key), Depends(rate_limit)])
def create_job(body: JobCreate, request: Request) -> dict:
    allowed, retry = security.job_limiter.check(client_ip(request))
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={"code": "RATE_LIMITED", "message": f"Job limit reached. Retry in {retry}s."},
            headers={"Retry-After": str(retry)},
        )
    if not local.has_room():
        raise HTTPException(
            status_code=507,
            detail={"code": "STORAGE_FULL", "message": "Temporary storage is full. Try again later."},
        )
    try:
        return jobs.create_job(body.url, body.quality.value)
    except security.ValidationError as exc:
        raise HTTPException(
            status_code=400, detail={"code": exc.code, "message": exc.message}
        )
    except jobs.JobError as exc:
        raise HTTPException(
            status_code=exc.http_status, detail={"code": exc.code, "message": exc.message}
        )


@router.get("/jobs", dependencies=[Depends(require_key), Depends(rate_limit)])
def list_jobs(limit: int = Query(default=10, ge=1, le=50)) -> dict:
    return {"jobs": jobs.list_jobs(limit)}


@router.get("/jobs/{job_id}", dependencies=[Depends(require_key), Depends(rate_limit)])
def get_job(job_id: str) -> dict:
    job = jobs.get_job(job_id)
    if not job:
        raise HTTPException(
            status_code=404, detail={"code": "JOB_NOT_FOUND", "message": "Job does not exist."}
        )
    if job["status"] == "COMPLETED" and jobs.expired(job_id):
        jobs.cleanup_once()
        job = jobs.get_job(job_id)
    return job


@router.get("/jobs/{job_id}/info", dependencies=[Depends(require_key), Depends(rate_limit)])
def job_info(job_id: str) -> dict:
    job = jobs.get_raw_job(job_id)
    if not job:
        raise HTTPException(
            status_code=404, detail={"code": "JOB_NOT_FOUND", "message": "Job does not exist."}
        )
    try:
        summary = _probe(job["url"])
    except downloader.DownloadError as exc:
        if job.get("title"):
            summary = {
                "title": job["title"],
                "duration": job.get("duration"),
                "thumbnail": job.get("thumbnail"),
                "qualities": [],
                "formats": [],
            }
        else:
            raise _media_error(exc)
    return {"job_id": job_id, "status": job["status"], **summary}


@router.get("/jobs/{job_id}/formats", dependencies=[Depends(require_key), Depends(rate_limit)])
def job_formats(job_id: str) -> dict:
    job = jobs.get_raw_job(job_id)
    if not job:
        raise HTTPException(
            status_code=404, detail={"code": "JOB_NOT_FOUND", "message": "Job does not exist."}
        )
    try:
        summary = _probe(job["url"])
    except downloader.DownloadError as exc:
        raise _media_error(exc)
    return {
        "job_id": job_id,
        "qualities": summary["qualities"],
        "formats": summary["formats"],
    }


@router.get("/jobs/{job_id}/download")
def download(
    job_id: str,
    key: str | None = Query(default=None),
    x_api_key: str | None = Header(default=None),
) -> FileResponse:
    # A browser <a download> cannot send headers, so the public client key is
    # also accepted as a query parameter. It is not a secret (see docs).
    if not _key_valid(x_api_key or key):
        raise HTTPException(
            status_code=401,
            detail={"code": "UNAUTHORIZED", "message": "Missing or invalid API key."},
        )
    try:
        path = jobs.download_path(job_id)
    except jobs.JobError as exc:
        raise HTTPException(
            status_code=exc.http_status, detail={"code": exc.code, "message": exc.message}
        )
    media_type = "audio/mp4" if path.suffix.lower() in (".m4a", ".mp3", ".opus") else "video/mp4"
    return FileResponse(path, media_type=media_type, filename=path.name)


@router.delete("/jobs/{job_id}", dependencies=[Depends(require_key), Depends(rate_limit)])
def delete_job(job_id: str) -> dict:
    try:
        if not jobs.delete_job(job_id):
            raise HTTPException(
                status_code=404, detail={"code": "JOB_NOT_FOUND", "message": "Job does not exist."}
            )
    except jobs.JobError as exc:
        raise HTTPException(
            status_code=exc.http_status, detail={"code": exc.code, "message": exc.message}
        )
    return {"deleted": True, "job_id": job_id}
