import os
import tempfile

# Configure the app before any backend module is imported by tests.
_TMP = tempfile.mkdtemp(prefix="fcm-tests-")
os.environ["DATA_DIR"] = _TMP
os.environ["DOWNLOAD_DIR"] = os.path.join(_TMP, "downloads")
os.environ["DB_PATH"] = os.path.join(_TMP, "jobs.db")
os.environ["CLIENT_API_KEY"] = "test-key"
os.environ["ADMIN_API_KEY"] = "admin-key"
os.environ["ALLOWED_HOSTS"] = "example.com,*.example.com,archive.org"
os.environ["ENABLE_SSRF_GUARD"] = "0"
os.environ["JOB_TTL_MINUTES"] = "1"
os.environ["MAX_FILESIZE_MB"] = "5"
os.environ["CLEANUP_INTERVAL_SECONDS"] = "3600"
os.environ["RATE_LIMIT_JOBS_PER_HOUR"] = "5"
