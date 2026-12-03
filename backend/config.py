"""Central configuration. All values come from environment variables."""
import os
from pathlib import Path

APP_NAME = "Free Cloud Media Downloader"
APP_VERSION = "1.0.0"
API_PREFIX = "/api/v1"


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _list(name: str, default: str) -> list[str]:
    raw = os.getenv(name, default)
    return [item.strip().lower() for item in raw.split(",") if item.strip()]


BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
FRONTEND_DIR = ROOT_DIR / "frontend"

DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))).resolve()
DOWNLOAD_DIR = Path(os.getenv("DOWNLOAD_DIR", str(DATA_DIR / "downloads"))).resolve()
DB_PATH = Path(os.getenv("DB_PATH", str(DATA_DIR / "jobs.db"))).resolve()

# --- Limits ---------------------------------------------------------------
MAX_CONCURRENT_JOBS = max(1, _int("MAX_CONCURRENT_JOBS", 2))
MAX_FILESIZE_MB = max(1, _int("MAX_FILESIZE_MB", 200))
JOB_TTL_MINUTES = max(1, _int("JOB_TTL_MINUTES", 60))
JOB_TIMEOUT_SECONDS = max(30, _int("JOB_TIMEOUT_SECONDS", 900))
MAX_URL_LENGTH = max(64, _int("MAX_URL_LENGTH", 2048))
MAX_DURATION_SECONDS = max(60, _int("MAX_DURATION_SECONDS", 7200))

# --- Rate limiting --------------------------------------------------------
RATE_LIMIT_JOBS_PER_HOUR = max(1, _int("RATE_LIMIT_JOBS_PER_HOUR", 10))
RATE_LIMIT_REQUESTS_PER_MINUTE = max(10, _int("RATE_LIMIT_REQUESTS_PER_MINUTE", 120))

# --- Security -------------------------------------------------------------
# This key is intentionally publishable: the browser client must send it.
# It is a rate-limit/abuse key, not a private secret.
CLIENT_API_KEY = os.getenv("CLIENT_API_KEY", "public-demo-key")
ADMIN_API_KEY = os.getenv("ADMIN_API_KEY", "")
ENABLE_SSRF_GUARD = os.getenv("ENABLE_SSRF_GUARD", "1") not in ("0", "false", "False")
CORS_ORIGINS = _list("CORS_ORIGINS", "*")

DEFAULT_ALLOWED_HOSTS = (
    "youtube.com,www.youtube.com,m.youtube.com,music.youtube.com,youtu.be,"
    "archive.org,www.archive.org,*.archive.org,"
    "blender.org,*.blender.org,"
    "wikimedia.org,*.wikimedia.org,"
    "vimeo.com,www.vimeo.com,"
    "soundcloud.com,www.soundcloud.com,"
    "dailymotion.com,www.dailymotion.com"
)
ALLOWED_HOSTS = _list("ALLOWED_HOSTS", DEFAULT_ALLOWED_HOSTS)

# --- External binaries ----------------------------------------------------
FFMPEG_LOCATION = os.getenv("FFMPEG_LOCATION", "").strip() or None
YTDLP_SOCKET_TIMEOUT = max(5, _int("YTDLP_SOCKET_TIMEOUT", 20))
YTDLP_RETRIES = max(0, _int("YTDLP_RETRIES", 2))

# --- Cleanup --------------------------------------------------------------
CLEANUP_INTERVAL_SECONDS = max(15, _int("CLEANUP_INTERVAL_SECONDS", 60))
JOB_RETENTION_HOURS = max(1, _int("JOB_RETENTION_HOURS", 24))
