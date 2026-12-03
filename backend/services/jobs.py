"""Job orchestration: create, run in a bounded thread pool, track and expire."""
import shutil
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .. import config
from ..models import db
from . import downloader, security


class JobError(Exception):
    def __init__(self, code: str, message: str, http_status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.http_status = http_status


_executor = ThreadPoolExecutor(
    max_workers=config.MAX_CONCURRENT_JOBS, thread_name_prefix="download-job"
)
_phase_lock = threading.Lock()


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def iso(value: datetime) -> str:
    return value.astimezone(timezone.utc).isoformat(timespec="seconds")


def _update(job_id: str, **fields) -> None:
    if not fields:
        return
    fields["updated_at"] = iso(utcnow())
    columns = ", ".join(f"{key} = ?" for key in fields)
    db.execute(
        f"UPDATE jobs SET {columns} WHERE id = ?",
        (*fields.values(), job_id),
    )


def _fail(job_id: str, code: str, message: str) -> None:
    _update(
        job_id,
        status="FAILED",
        error_code=code,
        error_message=message[:1000],
        progress=None,
        speed=None,
        eta=None,
    )


def public_view(job: dict) -> dict:
    view = {
        "job_id": job["id"],
        "source_url": job["url"],
        "title": job.get("title"),
        "requested_quality": job.get("requested_quality"),
        "actual_quality": job.get("actual_quality"),
        "file_size": job.get("filesize"),
        "duration": job.get("duration"),
        "thumbnail": job.get("thumbnail"),
        "status": job.get("status"),
        "progress": job.get("progress"),
        "speed": job.get("speed"),
        "eta": job.get("eta"),
        "downloaded_bytes": job.get("downloaded_bytes"),
        "total_bytes": job.get("total_bytes"),
        "error": None,
        "created_at": job.get("created_at"),
        "completed_at": job.get("completed_at"),
        "expires_at": job.get("expires_at"),
        "download_url": None,
    }
    if job.get("error_code"):
        view["error"] = {"code": job["error_code"], "message": job.get("error_message")}
    if job.get("status") == "COMPLETED" and job.get("file_path"):
        view["download_url"] = f"{config.API_PREFIX}/jobs/{job['id']}/download"
    return view


def get_job(job_id: str) -> dict | None:
    job = db.fetch_one("SELECT * FROM jobs WHERE id = ?", (job_id,))
    return public_view(job) if job else None


def get_raw_job(job_id: str) -> dict | None:
    return db.fetch_one("SELECT * FROM jobs WHERE id = ?", (job_id,))


def list_jobs(limit: int = 10) -> list[dict]:
    rows = db.fetch_all("SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?", (limit,))
    return [public_view(row) for row in rows]


def create_job(url: str, quality: str) -> dict:
    clean_url = security.validate_media_url(url)
    job_id = uuid.uuid4().hex[:16]
    created = iso(utcnow())
    db.execute(
        """INSERT INTO jobs (id, url, requested_quality, status, created_at, updated_at)
           VALUES (?, ?, ?, 'QUEUED', ?, ?)""",
        (job_id, clean_url, quality, created, created),
    )
    _executor.submit(_run_job, job_id)
    return get_job(job_id)


def _run_job(job_id: str) -> None:
    job = get_raw_job(job_id)
    if not job:
        return
    job_dir = config.DOWNLOAD_DIR / job_id
    try:
        _update(job_id, status="PROCESSING", error_code=None, error_message=None)
        info = downloader.probe(job["url"])

        if info.get("is_live"):
            raise downloader.DownloadError("LIVE_NOT_SUPPORTED", "Live streams are not supported.", 422)
        duration = info.get("duration")
        if duration and float(duration) > config.MAX_DURATION_SECONDS:
            raise downloader.DownloadError(
                "DURATION_TOO_LONG",
                f"Media is longer than the {config.MAX_DURATION_SECONDS // 60} minute limit.",
                422,
            )

        summary = downloader.summarize(info)
        _update(
            job_id,
            title=summary["title"],
            thumbnail=summary["thumbnail"],
            duration=summary["duration"],
        )
        _update(job_id, status="DOWNLOADING", progress=0.0)

        def on_progress(percent, speed, eta, downloaded, total):
            fields = {
                "progress": round(percent, 1) if percent is not None else None,
                "speed": float(speed) if speed else None,
                "eta": int(eta) if eta else None,
                "downloaded_bytes": int(downloaded) if downloaded else None,
                "total_bytes": int(total) if total else None,
            }
            _update(job_id, **fields)

        def on_phase(phase: str):
            with _phase_lock:
                current = get_raw_job(job_id)
            if current and current["status"] == "DOWNLOADING":
                _update(job_id, status=phase)

        result = downloader.download(job["url"], job["requested_quality"], job_dir, on_progress, on_phase)
        finished = utcnow()
        _update(
            job_id,
            status="COMPLETED",
            file_path=str(result["path"]),
            filesize=result["filesize"],
            ext=result["ext"],
            actual_quality=result["actual_quality"],
            title=result["title"],
            duration=result["duration"],
            thumbnail=result["thumbnail"],
            progress=100.0,
            speed=None,
            eta=0,
            completed_at=iso(finished),
            expires_at=iso(finished + timedelta(minutes=config.JOB_TTL_MINUTES)),
        )
    except downloader.DownloadError as exc:
        _fail(job_id, exc.code, exc.message)
    except Exception as exc:  # noqa: BLE001 - never leak internals to the client
        _fail(job_id, "INTERNAL_ERROR", f"Unexpected processing error: {type(exc).__name__}")


def delete_job(job_id: str) -> bool:
    job = get_raw_job(job_id)
    if not job:
        return False
    if job["status"] in ("QUEUED", "PROCESSING", "DOWNLOADING", "MERGING"):
        raise JobError("JOB_ACTIVE", "Job is still running. Wait for it to finish before deleting.", 409)
    _remove_files(job_id)
    db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
    return True


def _remove_files(job_id: str) -> None:
    job_dir = (config.DOWNLOAD_DIR / job_id).resolve()
    if config.DOWNLOAD_DIR.resolve() in job_dir.parents:
        shutil.rmtree(job_dir, ignore_errors=True)


def download_path(job_id: str) -> Path:
    job = get_raw_job(job_id)
    if not job or job["status"] != "COMPLETED" or not job.get("file_path"):
        raise JobError("NOT_READY", "Download is not ready.", 409)
    path = Path(job["file_path"]).resolve()
    if config.DOWNLOAD_DIR.resolve() not in path.parents or not path.is_file():
        raise JobError("EXPIRED", "The temporary file is no longer available.", 410)
    expires = job.get("expires_at")
    if expires and datetime.fromisoformat(expires) < utcnow():
        _remove_files(job_id)
        _update(job_id, status="EXPIRED", file_path=None)
        raise JobError("EXPIRED", "The temporary file has expired.", 410)
    return path


def expired(job_id: str) -> bool:
    job = get_raw_job(job_id)
    if not job or not job.get("expires_at"):
        return False
    return datetime.fromisoformat(job["expires_at"]) < utcnow()


def cleanup_once() -> int:
    """Delete expired files and old rows. Returns number of jobs cleaned."""
    now = utcnow()
    removed = 0
    rows = db.fetch_all("SELECT * FROM jobs")
    for job in rows:
        expires = job.get("expires_at")
        created = job.get("created_at")
        is_expired = expires and datetime.fromisoformat(expires) < now
        is_stale = created and datetime.fromisoformat(created) < now - timedelta(hours=config.JOB_RETENTION_HOURS)
        if job["status"] == "COMPLETED" and not is_expired and not is_stale:
            continue
        if is_expired and job["status"] == "COMPLETED":
            _remove_files(job["id"])
            _update(job["id"], status="EXPIRED", file_path=None)
            removed += 1
        elif is_stale:
            _remove_files(job["id"])
            db.execute("DELETE FROM jobs WHERE id = ?", (job["id"],))
            removed += 1
    return removed


def cleanup_loop(stop_event: threading.Event) -> None:
    while not stop_event.wait(config.CLEANUP_INTERVAL_SECONDS):
        try:
            cleanup_once()
        except Exception:  # noqa: BLE001 - cleanup must never kill the server
            pass


def mark_interrupted_jobs() -> None:
    """Jobs left QUEUED/PROCESSING by a previous process cannot resume."""
    db.execute(
        """UPDATE jobs SET status = 'FAILED', error_code = 'INTERRUPTED',
           error_message = 'Server restarted while the job was running. Please retry.',
           updated_at = ?
           WHERE status IN ('QUEUED', 'PROCESSING', 'DOWNLOADING', 'MERGING', 'UPLOADING')""",
        (iso(utcnow()),),
    )
